"""
Regression Intelligence Engine - Detects and prevents regression of previously fixed failures.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
import time
import hashlib

from .models import (
    RegressionBaseline, RegressionAlert, RegressionCause, RegressionRemediation,
    RegressionOutcome, PreventiveRule, generate_id, now_ms
)
from .event_bus import EventBus, EventTopics
from .models import generate_id, now_ms


class RemediationAction(str, Enum):
    REVERT = "REVERT"
    HOTFIX = "HOTFIX"
    FLAG_DISABLE = "FLAG_DISABLE"
    BASELINE_UPDATE = "BASELINE_UPDATE"


class RegressionIntelligenceEngine:
    """
    Detects and prevents regression of previously fixed failures.
    Pipeline: Baseline Maintenance → Monitoring → Alert → Correlation → 
    Attribution → Impact Analysis → Remediation → Verification → Learning
    """
    
    def __init__(
        self,
        event_bus: Any,
        config: Optional[Dict[str, Any]] = None
    ):
        self.event_bus = event_bus
        self.config = config or {}
        
        self._lock = threading.RLock()
        self._baselines: Dict[str, Any] = {}
        self._alerts: Dict[str, Any] = {}
        self._causes: Dict[str, Any] = {}
        self._remediations: Dict[str, Any] = {}
        self._outcomes: Dict[str, Any] = {}
        self._preventive_rules: Dict[str, Any] = {}
        
        self._change_sources: Dict[str, Callable] = {}  # change source name -> fetch function
        self._lookback_window_ms = 4 * 60 * 60 * 1000  # 4 hours default
        self._match_threshold = 0.90
        
        # Register change sources
        self._register_default_change_sources()
    
    def _register_default_change_sources(self) -> None:
        """Register default change data sources."""
        self.register_change_source("git", self._fetch_git_changes)
        self.register_change_source("ci", self._fetch_ci_changes)
        self.register_change_source("config", self._fetch_config_changes)
        self.register_change_source("feature_flags", self._fetch_flag_changes)
    
    def register_change_source(self, name: str, fetcher: Callable) -> None:
        """Register a change data source."""
        with self._lock:
            self._change_sources[name] = fetcher
    
    # ============================================================
    # 1. Baseline Maintenance
    # ============================================================
    
    def create_baseline(
        self,
        failure_fingerprint: Dict[str, Any],
        fix_description: str,
        fix_commit: str,
        verification: Dict[str, Any]
    ) -> Any:
        """
        Create a regression baseline after a failure is fixed.
        Called when FIE marks a failure as resolved.
        """
        baseline = RegressionBaseline(
            baseline_id=f"RB-{generate_id()}",
            fingerprint=failure_fingerprint,
            associated_fix={
                "commit_sha": fix_commit,
                "description": fix_description,
            },
            verification=verification,
        )
        
        with self._lock:
            self._baselines[baseline.baseline_id] = baseline
        
        return baseline
    
    def get_baseline(self, baseline_id: str) -> Optional[Any]:
        with self._lock:
            return self._baselines.get(baseline_id)
    
    def get_all_baselines(self) -> List[Any]:
        with self._lock:
            return list(self._baselines.values())
    
    # ============================================================
    # 2. Continuous Monitoring & Detection
    # ============================================================
    
    def check_symptom(self, symptom: Dict[str, Any]) -> Optional[Any]:
        """
        Check an incoming symptom (error, metric breach) against baselines.
        Returns RegressionAlert if match found.
        """
        # Compute fingerprint of symptom
        fingerprint = self._compute_fingerprint(symptom)
        
        # Match against baselines
        for baseline in self._baselines.values():
            match_score = self._match_fingerprint(fingerprint, baseline.fingerprint)
            
            if match_score >= self._match_threshold:
                alert = RegressionAlert(
                    alert_id=f"RA-{generate_id()}",
                    baseline_id=baseline.baseline_id,
                    observed=symptom,
                    confidence=match_score,
                )
                
                with self._lock:
                    self._alerts[alert.alert_id] = alert
                
                # Trigger async analysis
                self._analyze_alert_async(alert)
                
                return alert
        
        return None
    
    def _compute_fingerprint(self, symptom: Dict[str, Any]) -> Dict[str, Any]:
        """Compute fingerprint from symptom for matching."""
        return {
            "error_type": symptom.get("error_type", ""),
            "stacktrace_hash": hashlib.sha256(
                symptom.get("stacktrace", "").encode()
            ).hexdigest()[:16],
            "metric_signature": {
                k: v for k, v in symptom.get("metrics", {}).items()
                if k in ["latency_p95", "error_rate", "throughput"]
            },
        }
    
    def _match_fingerprint(self, fp1: Dict, fp2: Dict) -> float:
        """Calculate similarity between two fingerprints."""
        score = 0.0
        weights = {"error_type": 0.4, "stacktrace_hash": 0.4, "metric_signature": 0.2}
        
        if fp1.get("error_type") == fp2.get("error_type"):
            score += weights["error_type"]
        
        if fp1.get("stacktrace_hash") == fp2.get("stacktrace_hash"):
            score += weights["stacktrace_hash"]
        
        # Metric signature similarity
        m1 = fp1.get("metric_signature", {})
        m2 = fp2.get("metric_signature", {})
        if m1 and m2:
            common_keys = set(m1.keys()) & set(m2.keys())
            if common_keys:
                diffs = [abs(m1[k] - m2[k]) for k in common_keys]
                avg_diff = sum(diffs) / len(diffs)
                # Normalize: assume max acceptable diff is 50%
                metric_score = max(0, 1 - avg_diff / 0.5)
                score += weights["metric_signature"] * metric_score
        
        return min(1.0, score)
    
    # ============================================================
    # 3. Change Correlation
    # ============================================================
    
    def _analyze_alert_async(self, alert: Any) -> None:
        """Analyze alert: correlate with changes, attribute cause, recommend remediation."""
        # Get recent changes
        changes = self._get_recent_changes(alert.observed.get("timestamp", now_ms()))
        
        # Attribute cause
        cause = self._attribute_cause(alert, changes)
        
        with self._lock:
            self._causes[alert.alert_id] = cause
        
        # Assess impact
        impact = self._assess_impact(alert, cause)
        
        # Recommend remediation
        remediation = self._recommend_remediation(alert, cause, impact)
        
        with self._lock:
            self._remediations[alert.alert_id] = remediation
        
        # Emit event for notification
        self._emit_remediation_event(alert, cause, remediation)
    
    def _get_recent_changes(self, since_ms: int) -> Dict[str, List[Dict]]:
        """Fetch changes from all registered sources within lookback window."""
        window_start = since_ms - self._lookback_window_ms
        changes = {}
        
        for source_name, fetcher in self._change_sources.items():
            try:
                changes[source_name] = fetcher(window_start, since_ms)
            except Exception as e:
                changes[source_name] = [{"error": str(e)}]
        
        return changes
    
    def _fetch_git_changes(self, start: int, end: int) -> List[Dict]:
        """Fetch git commits in time window."""
        # In production: call git log --since=... --until=...
        # For now, return mock data
        return []
    
    def _fetch_ci_changes(self, start: int, end: int) -> List[Dict]:
        """Fetch CI/CD deployment events."""
        return []
    
    def _fetch_config_changes(self, start: int, end: int) -> List[Dict]:
        """Fetch configuration changes."""
        return []
    
    def _fetch_flag_changes(self, start: int, end: int) -> List[Dict]:
        """Fetch feature flag changes."""
        return []
    
    # ============================================================
    # 4. Probabilistic Attribution
    # ============================================================
    
    def _attribute_cause(self, alert: Any, changes: Dict[str, List]) -> Any:
        """Score each change by probability of causing the regression."""
        scored_changes = []
        
        for source, change_list in changes.items():
            for change in change_list:
                if isinstance(change, dict) and "error" in change:
                    continue
                
                score = self._score_change_causality(change, alert, source)
                
                if score > 0.1:  # Minimum threshold
                    scored_changes.append({
                        "change_id": change.get("id", f"{source}-{hash(str(change))}"),
                        "source": source,
                        "probability": score,
                        "evidence": self._generate_evidence(change, alert, source),
                        "change_details": change,
                    })
        
        # Sort by probability
        scored_changes.sort(key=lambda x: x["probability"], reverse=True)
        
        top_cause = scored_changes[0] if scored_changes else None
        
        return RegressionCause(
            cause_id=f"RC-{generate_id()}",
            alert_id=alert.alert_id,
            cause=top_cause if top_cause else {"probability": 0},
            all_candidates=scored_changes,
        )
    
    def _score_change_causality(
        self,
        change: Dict,
        alert: Any,
        source: str
    ) -> float:
        """Score probability that change caused the regression."""
        score = 0.0
        
        # Touch-point analysis: did change touch failing component?
        failing_component = alert.observed.get("source_harness", "").lower()
        change_files = change.get("files_changed", [])
        change_components = change.get("components", [])
        
        if failing_component in str(change_components).lower():
            score += 0.4
        if any(failing_component in f.lower() for f in change_files):
            score += 0.3
        
        # Historical impact: has this type of change caused regressions before?
        change_type = change.get("type", "")
        if change_type in ["timeout_config", "dependency_upgrade", "schema_change"]:
            score += 0.2
        
        # Temporal proximity
        change_time = change.get("timestamp", 0)
        alert_time = alert.observed.get("timestamp", now_ms())
        time_diff = abs(alert_time - change_time)
        if time_diff < 3600000:  # 1 hour
            score += 0.2
        elif time_diff < 3600000 * 4:  # 4 hours
            score += 0.1
        
        # Ownership: does the change author own the failing component?
        # (Simplified)
        
        return min(1.0, score)
    
    def _generate_evidence(self, change: Dict, alert: Any, source: str) -> List[str]:
        """Generate human-readable evidence for attribution."""
        evidence = [f"Change source: {source}"]
        
        if "commit_sha" in change:
            evidence.append(f"Commit: {change['commit_sha'][:8]}")
        if "description" in change:
            evidence.append(f"Description: {change['description'][:100]}")
        if "files_changed" in change:
            evidence.append(f"Files: {', '.join(change['files_changed'][:5])}")
        
        return evidence
    
    # ============================================================
    # 5. Impact Analysis
    # ============================================================
    
    def _assess_impact(self, alert: Any, cause: Any) -> Dict[str, Any]:
        """Assess impact of regression."""
        baseline = self._baselines.get(cause.baseline_id) if hasattr(cause, 'baseline_id') else None
        severity = baseline.severity if baseline else "MEDIUM"
        
        return {
            "severity": severity,
            "mission_degradation": 0.4 if severity == "HIGH" else 0.2,
            "estimated_cost_per_hour": 1000 if severity == "CRITICAL" else 500,
        }
    
    # ============================================================
    # 5. Remediation Recommendation
    # ============================================================
    
    def _recommend_remediation(
        self,
        alert: Any,
        cause: Any,
        impact: Dict[str, Any]
    ) -> Any:
        """Recommend concrete remediation action."""
        top_change = cause.cause if cause else {}
        change_type = top_change.get("change_details", {}).get("type", "")
        
        if top_change.get("probability", 0) >= 0.8:
            action = RemediationAction.REVERT
            desc = f"Revert {top_change.get('source', 'change')} ({top_change.get('change_details', {}).get('commit_sha', 'unknown')[:8]})"
        elif "feature_flag" in str(top_change).lower():
            action = RemediationAction.FLAG_DISABLE
            desc = f"Disable feature flag: {top_change.get('change_details', {}).get('flag_name', 'unknown')}"
        elif change_type in ["config", "timeout"]:
            action = RemediationAction.HOTFIX
            desc = f"Apply hotfix to {change_type} configuration"
        else:
            action = RemediationAction.HOTFIX
            desc = "Apply targeted fix for regression root cause"
        
        # Check if behavior might now be acceptable
        if alert.observed.get("severity") == "LOW":
            action = RemediationAction.BASELINE_UPDATE
            desc = "Observed behavior within acceptable bounds; update baseline"
        
        remediation = RegressionRemediation(
            remediation_id=f"RMD-{generate_id()}",
            alert_id=alert.alert_id,
            action=action,
            target=top_change.get("change_id", "unknown"),
            description=desc,
            priority="P1" if impact.get("severity") in ["HIGH", "CRITICAL"] else "P2",
            estimated_rollout=now_ms() + 3600000,  # 1 hour
        )
        
        return remediation
    
    # ============================================================
    # 6. Verification & Closure
    # ============================================================
    
    def verify_remediation(self, alert_id: str, remediation_applied: bool) -> Any:
        """Verify remediation effectiveness."""
        alert = self._alerts.get(alert_id)
        if not alert:
            raise ValueError(f"Alert {alert_id} not found")
        
        # Wait for observation window
        time.sleep(5)  # In production: poll metrics
        
        # Check if fingerprint still appears
        # In production: query metrics store
        signature_gone = True  # Mock
        
        outcome = RegressionOutcome(
            outcome_id=f"RO-{generate_id()}",
            alert_id=alert_id,
            status="RESOLVED" if signature_gone else "FAILED",
            effectiveness=1.0 if signature_gone else 0.0,
            lessons_learned="Regression signature eliminated" if signature_gone else "Remediation ineffective; escalate to FIE",
        )
        
        with self._lock:
            self._outcomes[alert_id] = outcome
        
        if signature_gone:
            self._generate_preventive_rule(alert, cause)
        
        return outcome
    
    # ============================================================
    # 7. Learning Update
    # ============================================================
    
    def _generate_preventive_rule(self, alert: Any, cause: Any) -> Any:
        """Generate preventive rule from resolved regression."""
        top_change = cause.cause if cause else {}
        
        rule = PreventiveRule(
            rule_id=f"PR-{generate_id()}",
            description=f"Prevent regression from {top_change.get('source', 'change')}",
            rule_type="TEST_GATE" if "test" in str(top_change).lower() else "LINTER_RULE",
            config={
                "trigger": "regression_fingerprint_match",
                "action": "fail_build",
            },
            created_from=f"{alert.alert_id}-{cause.cause_id if cause else 'unknown'}",
        )
        
        with self._lock:
            self._preventive_rules[rule.rule_id] = rule
        
        return rule
    
    # ============================================================
    # Query Methods
    # ============================================================
    
    def get_active_alerts(self) -> List[Any]:
        with self._lock:
            return [a for a in self._alerts.values() if a.status == "ACTIVE"]
    
    def get_remediation(self, alert_id: str) -> Optional[Any]:
        with self._lock:
            return self._remediations.get(alert_id)
    
    def get_metrics(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "total_baselines": len(self._baselines),
                "active_alerts": len([a for a in self._alerts.values() if a.status == "ACTIVE"]),
                "resolved_alerts": len([a for a in self._alerts.values() if a.status == "RESOLVED"]),
                "preventive_rules": len(self._preventive_rules),
                "avg_attribution_confidence": sum(
                    c.cause.get("probability", 0) for c in self._causes.values()
                ) / max(1, len(self._causes)),
            }
    
    def _emit_remediation_event(self, alert: Any, cause: Any, remediation: Any) -> None:
        """Emit event for notification systems."""
        pass  # Would publish to event bus
    
    def close(self) -> None:
        pass
    
    def __enter__(self) -> "RegressionIntelligenceEngine":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        pass