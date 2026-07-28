"""
Failure Intelligence Engine - Turns every failure into organizational learning.
Detects, classifies, analyzes root cause, discovers violated assumptions, 
generates improvement actions, and verifies closure.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
import time
from datetime import datetime

from .models import (
    FailureRecord, FailureInsight, FailureCategory, FailureSeverity,
    AssumptionViolation, ImprovementAction, ActionOutcome,
    generate_id, now_ms
)
from .event_bus import EventBus, EventTopics
from .assumption_store import AssumptionStore
from .evidence_log import EvidenceLog
from .knowledge_updater import KnowledgeUpdater
from .models import generate_id, now_ms


class FailureIntelligenceEngine:
    """
    Transforms failures into structured intelligence.
    Pipeline: Detection → Classification → Impact Analysis → RCA → 
    Assumption Discovery → Knowledge Synthesis → Improvement Recommendation → Verification
    """
    
    def __init__(
        self,
        event_bus: EventBus,
        assumption_store: AssumptionStore,
        evidence_log: Any,
        knowledge_updater: Any,
        config: Optional[Dict[str, Any]] = None
    ):
        self.event_bus = event_bus
        self.assumption_store = assumption_store
        self.evidence_log = evidence_log
        self.knowledge_updater = knowledge_updater
        self.config = config or {}
        
        self._lock = threading.RLock()
        self._failure_records: Dict[str, Any] = {}
        self._insights: Dict[str, Any] = {}
        self._improvement_actions: Dict[str, Any] = {}
        self._action_outcomes: Dict[str, Any] = {}
        
        # Subscribe to error events
        self._subscribe_to_errors()
    
    def _subscribe_to_errors(self) -> None:
        """Subscribe to error events from all harnesses."""
        self.event_bus.subscribe(
            EventTopics.GOVERNANCE_ACTION,
            "fie-gov",
            self._handle_governance_action
        )
        # Subscribe to error events from all harnesses
        for topic in [
            "coach.signal.error",
            "coach.prospect.error", 
            "coach.research.error",
            "coach.outreach.error",
            "coach.human_review.error",
            "coach.conversation.error",
            "coach.feedback.error",
            "coach.governance.error",
        ]:
            try:
                self.event_bus.subscribe(
                    topic,
                    f"fie-{topic.split('.')[-2]}",
                    self._handle_harness_error
                )
            except:
                pass  # Topic may not exist yet
    
    def _handle_harness_error(self, payload: Dict[str, Any]) -> None:
        """Handle error event from a harness."""
        try:
            self.record_failure(
                source_harness=payload.get("source_harness", "UNKNOWN"),
                event_type=payload.get("event_type", "exception"),
                error_type=payload.get("error_type", "UNKNOWN"),
                stacktrace=payload.get("stacktrace", ""),
                context=payload.get("context", {})
            )
        except Exception as e:
            print(f"FIE: Error handling harness error: {e}")
    
    def _handle_governance_action(self, payload: Dict[str, Any]) -> None:
        """Handle governance violations as failures."""
        if payload.get("decision") in ["BLOCK", "QUARANTINE", "ESCALATE"]:
            self.record_failure(
                source_harness="Governance",
                event_type="governance_violation",
                error_type=payload.get("violations", [{}])[0].get("policy_id", "GOVERNANCE"),
                stacktrace="",
                context=payload
            )
    
    def record_failure(
        self,
        source_harness: str,
        event_type: str,
        error_type: str,
        stacktrace: str,
        context: Dict[str, Any]
    ) -> Any:
        """
        Main entry point: record a failure and trigger the full FIE pipeline.
        """
        failure = FailureRecord(
            failure_id=f"FI-{generate_id()}",
            timestamp=now_ms(),
            source_harness=source_harness,
            event_type=event_type,
            error_type=error_type,
            stacktrace=stacktrace,
            context=context,
        )
        
        with self._lock:
            self._failure_records[failure.failure_id] = failure
        
        # Trigger async processing
        self._process_failure_async(failure)
        
        return failure
    
    def _process_failure_async(self, failure: Any) -> None:
        """Process failure through full FIE pipeline asynchronously."""
        # In production, use a thread pool or message queue
        self._classify(failure)
        self._analyze_impact(failure)
        root_causes = self._root_cause_analysis(failure)
        assumption_violations = self._discover_hidden_assumptions(failure, root_causes)
        insight = self._synthesize_knowledge(failure, root_causes, assumption_violations)
        self._recommend_improvements(insight)
    
    # ============================================================
    # 1. Detection (already done via event subscription)
    # ============================================================
    
    # ============================================================
    # 2. Classification
    # ============================================================
    
    def _classify(self, failure: Any) -> None:
        """Classify failure by taxonomy."""
        error_type = failure.error_type.lower()
        stacktrace = failure.stacktrace.lower()
        
        # Determine category
        if any(kw in error_type for kw in ["validation", "schema", "parse", "format"]):
            category = FailureCategory.VALIDATION_ERROR
        elif "timeout" in error_type or "timeout" in stacktrace:
            category = FailureCategory.TIMEOUT
        elif any(kw in error_type for kw in ["memory", "disk", "cpu", "resource", "oom"]):
            category = FailureCategory.RESOURCE_EXHAUSTION
        elif any(kw in error_type for kw in ["logic", "assert", "null", "attribute", "key", "index"]):
            category = FailureCategory.LOGIC_FAULT
        elif any(kw in error_type for kw in ["integrity", "hash", "chain", "tamper", "crypto"]):
            category = FailureCategory.INTEGRITY_VIOLATION
        elif any(kw in error_type for kw in ["connection", "external", "dependency", "service", "api"]):
            category = FailureCategory.EXTERNAL_DEPENDENCY_FAIL
        else:
            category = FailureCategory.LOGIC_FAULT
        
        # Determine severity
        severity = FailureSeverity.MEDIUM
        if "critical" in stacktrace or "fatal" in stacktrace:
            severity = FailureSeverity.CRITICAL
        elif "high" in stacktrace or "crash" in stacktrace:
            severity = FailureSeverity.HIGH
        elif "warning" in stacktrace:
            severity = FailureSeverity.LOW
        
        # Store classification
        with self._lock:
            if failure.failure_id in self._failure_records:
                self._failure_records[failure.failure_id].category = category
                self._failure_records[failure.failure_id].severity = severity
    
    # ============================================================
    # 3. Impact Analysis
    # ============================================================
    
    def _analyze_impact(self, failure: Any) -> None:
        """Estimate stakeholder impact."""
        # Use impact matrix based on harness and severity
        impact_map = {
            "SignalMonitoring": {"trainee": 0.3, "instructor": 0.2, "mission": 0.4, "safety": 0.2, "cost": 500},
            "ProspectIdentification": {"trainee": 0.2, "instructor": 0.3, "mission": 0.3, "safety": 0.1, "cost": 300},
            "Research": {"trainee": 0.2, "instructor": 0.4, "mission": 0.2, "safety": 0.1, "cost": 200},
            "OutreachGeneration": {"trainee": 0.4, "instructor": 0.3, "mission": 0.3, "safety": 0.3, "cost": 1000},
            "HumanReview": {"trainee": 0.5, "instructor": 0.5, "mission": 0.4, "safety": 0.2, "cost": 800},
            "ConversationManagement": {"trainee": 0.3, "instructor": 0.2, "mission": 0.2, "safety": 0.1, "cost": 400},
            "FeedbackLearning": {"trainee": 0.2, "instructor": 0.3, "mission": 0.2, "safety": 0.1, "cost": 300},
            "Governance": {"trainee": 0.4, "instructor": 0.4, "mission": 0.5, "safety": 0.5, "cost": 2000},
        }
        
        base_impact = impact_map.get(failure.source_harness, {
            "trainee": 0.3, "instructor": 0.3, "mission": 0.3, "safety": 0.2, "cost": 1000
        })
        
        severity_multiplier = {
            "LOW": 0.5,
            "MEDIUM": 1.0,
            "HIGH": 1.5,
            "CRITICAL": 2.0,
        }.get(failure.severity.value if hasattr(failure, 'severity') else "MEDIUM", 1.0)
        
        impact = {
            "affected_roles": list(base_impact.keys())[:3],
            "mission_degradation": min(1.0, base_impact.get("mission", 0.3) * severity_multiplier),
            "safety_risk": ["LOW", "MEDIUM", "HIGH", "CRITICAL"][min(3, int(base_impact.get("safety", 0.2) * severity_multiplier * 2))],
            "estimated_cost_usd": int(base_impact.get("cost", 1000) * severity_multiplier),
        }
        
        with self._lock:
            if failure.failure_id in self._failure_records:
                self._failure_records[failure.failure_id].impact = impact
    
    # ============================================================
    # 4. Root Cause Analysis
    # ============================================================
    
    def _root_cause_analysis(self, failure: Any) -> List[Dict[str, Any]]:
        """Generate root cause hypotheses."""
        hypotheses = []
        
        # Rule-based heuristics
        error_type = failure.error_type.lower()
        stacktrace = failure.stacktrace.lower()
        
        # Heuristic rules
        rules = [
            (["null", "none", "attribute"], "Missing null-check/guard clause", 0.85, ["stacktrace"]),
            (["timeout", "timed out"], "Timeout configuration too aggressive or dependency slow", 0.8, ["config", "metrics"]),
            (["memory", "oom", "out of memory"], "Memory leak or insufficient allocation", 0.75, ["memory_profile", "config"]),
            (["connection", "refused", "unreachable"], "External dependency unavailable", 0.85, ["network_logs", "dependency_health"]),
            (["validation", "schema", "parse", "format"], "Input validation missing or schema drift", 0.9, ["input_samples", "schema_registry"]),
            (["integrity", "hash", "chain", "tamper"], "Data integrity violation detected", 0.95, ["audit_log", "hash_verification"]),
            (["key", "index", "attribute"], "Missing dictionary key or object attribute", 0.88, ["input_validation", "defensive_coding"]),
            (["permission", "unauthorized", "forbidden"], "Authorization/permission misconfiguration", 0.8, ["rbac_config", "token_scopes"]),
        ]
        
        for keywords, description, confidence, evidence in rules:
            if any(kw in error_type for kw in keywords) or any(kw in stacktrace for kw in keywords):
                hypotheses.append({
                    "description": description,
                    "confidence": confidence,
                    "evidence": evidence,
                })
        
        # Default if no rules match
        if not hypotheses:
            hypotheses.append({
                "description": f"Unhandled error type: {failure.error_type}",
                "confidence": 0.3,
                "evidence": ["stacktrace", "context"],
            })
        
        # Sort by confidence
        hypotheses.sort(key=lambda h: h["confidence"], reverse=True)
        return hypotheses[:3]  # Top 3
    
    # ============================================================
    # 5. Hidden Assumption Discovery
    # ============================================================
    
    def _discover_hidden_assumptions(
        self,
        failure: Any,
        root_causes: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Cross-reference root causes with Assumption Store."""
        violations = []
        
        for cause in root_causes:
            # Search assumption store for related assumptions
            assumptions = self.assumption_store.get_assumptions()
            
            for assumption in assumptions:
                # Check if assumption, if false, would enable this cause
                if self._assumption_violated_by_cause(assumption, cause):
                    violations.append({
                        "assumption_id": assumption.content.assumption_id,
                        "statement": assumption.content.statement,
                        "why_violated": f"Cause '{cause['description']}' contradicts assumption",
                        "confidence": min(0.9, 0.5 + 0.4 * cause.get("confidence", 0.5)),
                    })
        
        return violations
    
    def _assumption_violated_by_cause(self, assumption: Any, cause: Dict[str, Any]) -> bool:
        """Check if assumption, if false, would enable the cause."""
        assumption_text = assumption.content.statement.lower()
        cause_desc = cause.get("description", "").lower()
        
        # Simple keyword matching - in production use semantic similarity
        assumption_keywords = set(assumption_text.split())
        cause_keywords = set(cause_desc.split())
        
        overlap = assumption_keywords & cause_keywords
        return len(overlap) > 2  # At least 3 shared keywords
    
    # ============================================================
    # 6. Knowledge Synthesis (FailureInsight)
    # ============================================================
    
    def _synthesize_knowledge(
        self,
        failure: Any,
        root_causes: List[Dict[str, Any]],
        violated_assumptions: List[Dict[str, Any]]
    ) -> Any:
        """Create immutable FailureInsight."""
        insight = FailureInsight(
            insight_id=f"FI-{generate_id()}",
            failure_id=failure.failure_id,
            category=failure.category.value if hasattr(failure, 'category') else "UNCLASSIFIED",
            severity=failure.severity.value if hasattr(failure, 'severity') else "MEDIUM",
            impact=failure.impact if hasattr(failure, 'impact') else {},
            root_causes=root_causes,
            violated_assumptions=violated_assumptions,
            recommended_actions=[],  # Filled next
        )
        
        with self._lock:
            self._insights[insight.insight_id] = insight
        
        # Notify knowledge updater
        if self.knowledge_updater:
            self.knowledge_updater.integrate_failure_insight(insight)
        
        return insight
    
    # ============================================================
    # 7. Improvement Recommendation
    # ============================================================
    
    def _recommend_improvements(self, insight: Any) -> None:
        """Generate concrete improvement actions from insight."""
        actions = []
        
        for cause in insight.root_causes:
            # Map root cause patterns to remediation patterns
            desc = cause.get("description", "").lower()
            
            if "null-check" in desc or "guard clause" in desc:
                actions.append(ImprovementAction(
                    action_id=f"IMP-{generate_id()}",
                    description="Add defensive null-check and default value handling",
                    priority="P1",
                    owner=f"{insight.source_harness} team",
                    due=now_ms() + 7 * 24 * 3600 * 1000,
                    verification="Unit test coverage ≥ 90% for null-input scenarios; no regression in latency",
                ))
            
            elif "timeout" in desc:
                actions.append(ImprovementAction(
                    action_id=f"IMP-{generate_id()}",
                    description="Increase timeout and add circuit breaker; add latency SLO alert",
                    priority="P1",
                    owner="Platform team",
                    due=now_ms() + 7 * 24 * 3600 * 1000,
                    verification="Load test at 2x traffic; p99 latency < threshold; circuit breaker triggers correctly",
                ))
            
            elif "validation" in desc or "schema" in desc:
                actions.append(ImprovementAction(
                    action_id=f"IMP-{generate_id()}",
                    description="Add input validation at API boundary; update schema registry with new version",
                    priority="P1",
                    owner="API team",
                    due=now_ms() + 5 * 24 * 3600 * 1000,
                    verification="Contract tests pass; schema registry compatibility check passes; zero parse failures in 24h",
                ))
            
            elif "integrity" in desc or "hash" in desc:
                actions.append(ImprovementAction(
                    action_id=f"IMP-{generate_id()}",
                    description="Add Merkle tree verification on write; add tamper-evident audit log",
                    priority="P0",
                    owner="Security team",
                    due=now_ms() + 3 * 24 * 3600 * 1000,
                    verification="Penetration test passes; hash chain verification runs in CI; zero integrity failures in 30 days",
                ))
            
            # Default remediation
            else:
                actions.append(ImprovementAction(
                    action_id=f"IMP-{generate_id()}",
                    description=f"Investigate and remediate root cause: {cause.get('description', 'unknown')}",
                    priority="P2",
                    owner=f"{cause.get('source', 'Engineering')} team",
                    due=now_ms() + 14 * 24 * 3600 * 1000,
                    verification="Root cause eliminated; no recurrence in 30 days; regression test added",
                ))
        
        # Store actions
        with self._lock:
            for action in actions:
                self._improvement_actions[action.action_id] = action
        
        # Update insight with recommended actions
        with self._lock:
            if insight.insight_id in self._insights:
                self._insights[insight.insight_id].recommended_actions = actions
    
    # ============================================================
    # 8. Verification & Closure
    # ============================================================
    
    def verify_action(self, action_id: str, effectiveness_metric: float) -> Any:
        """Record action outcome and check effectiveness."""
        action = self._improvement_actions.get(action_id)
        if not action:
            raise ValueError(f"Action {action_id} not found")
        
        outcome = ActionOutcome(
            action_id=action_id,
            status="EFFECTIVE" if effectiveness_metric >= 0.8 else "INEFFECTIVE",
            effectiveness_metric=effectiveness_metric,
            lessons_learned=f"Effectiveness: {effectiveness_metric:.0%}",
        )
        
        with self._lock:
            self._action_outcomes[action_id] = outcome
        
        # If effective, create preventive rule
        if effectiveness_metric >= 0.8:
            self._create_preventive_rule(action_id)
        
        return outcome
    
    def _create_preventive_rule(self, action_id: str) -> None:
        """Create a preventive rule from effective action."""
        # This would integrate with CI/CD gates, linters, etc.
        pass
    
    # ============================================================
    # Query Methods
    # ============================================================
    
    def get_insight(self, insight_id: str) -> Optional[Any]:
        with self._lock:
            return self._insights.get(insight_id)
    
    def get_all_insights(self) -> List[Any]:
        with self._lock:
            return list(self._insights.values())
    
    def get_actions_for_harness(self, harness: str) -> List[Any]:
        with self._lock:
            return [
                a for a in self._improvement_actions.values()
                if harness in a.content.owner
            ]
    
    def get_open_actions(self) -> List[Any]:
        with self._lock:
            return [a for a in self._improvement_actions.values() if a.status == "OPEN"]
    
    def get_recurrence_rate(self, days: int = 90) -> float:
        """Calculate failure recurrence rate."""
        cutoff = now_ms() - (days * 24 * 3600 * 1000)
        total = 0
        recurrences = 0
        
        with self._lock:
            for insight in self._insights.values():
                # Simplified: check if similar failure occurred before
                total += 1
                # In production, check fingerprint similarity
        
        return recurrences / max(1, total)
    
    def get_metrics(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "total_failures": len(self._failure_records),
                "total_insights": len(self._insights),
                "total_actions": len(self._improvement_actions),
                "open_actions": len([a for a in self._improvement_actions.values() if a.status == "OPEN"]),
                "resolved_actions": len([a for a in self._action_outcomes.values() if a.status == "EFFECTIVE"]),
                "recurrence_rate_90d": self.get_recurrence_rate(90),
            }
    
    def close(self) -> None:
        pass
    
    def __enter__(self) -> "FailureIntelligenceEngine":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        pass