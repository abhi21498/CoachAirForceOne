"""Governance Policy Engine - Core validation orchestration."""

from __future__ import annotations

import hashlib
import threading
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from collections import defaultdict

from kernel.models import GovernanceDecision, GovernanceAction
from harnesses.governance.fetcher import ValidationTarget, TargetType


class ViolationSeverity(str, Enum):
    """Violation severity levels."""
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class PolicyDomain(str, Enum):
    """Policy domain categories."""
    PII = "PII"
    CLASSIFICATION = "CLASSIFICATION"
    TOXICITY = "TOXICITY"
    RATE_LIMIT = "RATE_LIMIT"
    CONTENT = "CONTENT"


@dataclass
class Violation:
    """A policy violation detected during validation."""
    policy_id: str
    rule_id: str
    severity: ViolationSeverity
    description: str
    matched_text: str
    location: str
    domain: PolicyDomain
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ValidationResult:
    """Result of a single validation pass."""
    target_id: str
    target_type: TargetType
    violations: List[Violation]
    passed: bool
    checked_domains: Set[PolicyDomain]
    timestamp: int = field(default_factory=lambda: int(time.time() * 1000))

    @property
    def has_critical(self) -> bool:
        return any(v.severity == ViolationSeverity.CRITICAL for v in self.violations)

    @property
    def has_warnings(self) -> bool:
        return any(v.severity == ViolationSeverity.WARNING for v in self.violations)

    @property
    def decision(self) -> GovernanceDecision:
        """Determine governance decision based on violations."""
        if self.has_critical:
            return GovernanceDecision.BLOCK
        if self.has_warnings:
            return GovernanceDecision.QUARANTINE
        return GovernanceDecision.ALLOW


class BaseDetector(ABC):
    """Abstract base class for all policy detectors."""

    def __init__(self, policy_id: str, domain: PolicyDomain, config: Optional[Dict[str, Any]] = None):
        self.policy_id = policy_id
        self.domain = domain
        self.config = config or {}
        self._enabled = True

    @property
    def enabled(self) -> bool:
        return self._enabled

    def enable(self) -> None:
        self._enabled = True

    def disable(self) -> None:
        self._enabled = False

    @abstractmethod
    def check(self, target: ValidationTarget) -> List[Violation]:
        """Check target for violations. Returns list of violations found."""
        pass

    def _create_violation(
        self,
        rule_id: str,
        severity: ViolationSeverity,
        description: str,
        matched_text: str,
        location: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Violation:
        return Violation(
            policy_id=self.policy_id,
            rule_id=rule_id,
            severity=severity,
            description=description,
            matched_text=matched_text,
            location=location,
            domain=self.domain,
            metadata=metadata or {},
        )


class PolicyEngine:
    """
    Main policy engine that orchestrates all detectors.
    
    Features:
    - Pluggable detectors for different policy domains
    - Hot-reload capability for policy configuration
    - Audit logging with hash chain
    - Fail-closed behavior on errors
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self._detectors: List[BaseDetector] = []
        self._lock = threading.RLock()
        self._audit_hash = "0" * 64  # Genesis hash
        self._audit_log: List[Dict[str, Any]] = []
        self._stats = {
            "total_validated": 0,
            "allowed": 0,
            "blocked": 0,
            "quarantined": 0,
            "escalated": 0,
            "errors": 0,
        }

    def register_detector(self, detector: BaseDetector) -> None:
        """Register a new detector."""
        with self._lock:
            self._detectors.append(detector)

    def unregister_detector(self, policy_id: str) -> bool:
        """Remove a detector by policy ID."""
        with self._lock:
            for i, det in enumerate(self._detectors):
                if det.policy_id == policy_id:
                    self._detectors.pop(i)
                    return True
        return False

    def get_detectors(self) -> List[BaseDetector]:
        """Get all registered detectors."""
        with self._lock:
            return list(self._detectors)

    def validate(self, target: ValidationTarget) -> ValidationResult:
        """
        Run all enabled detectors against a validation target.
        
        Args:
            target: The content to validate
            
        Returns:
            ValidationResult with violations and decision
        """
        all_violations = []
        checked_domains = set()
        
        with self._lock:
            detectors = [d for d in self._detectors if d.enabled]

        for detector in detectors:
            try:
                violations = detector.check(target)
                all_violations.extend(violations)
                checked_domains.add(detector.domain)
            except Exception as e:
                # Fail-closed: treat detector errors as critical violations
                all_violations.append(
                    Violation(
                        policy_id=detector.policy_id,
                        rule_id="DETECTOR_ERROR",
                        severity=ViolationSeverity.CRITICAL,
                        description=f"Detector error: {str(e)}",
                        matched_text="",
                        location="detector",
                        domain=detector.domain,
                        metadata={"error": str(e)},
                    )
                )
                self._stats["errors"] += 1

        result = ValidationResult(
            target_id=target.target_id,
            target_type=target.target_type,
            violations=all_violations,
            passed=not any(v.severity in (ViolationSeverity.CRITICAL, ViolationSeverity.WARNING) for v in all_violations),
            checked_domains=checked_domains,
        )

        # Update stats
        with self._lock:
            self._stats["total_validated"] += 1
            if result.decision == GovernanceDecision.ALLOW:
                self._stats["allowed"] += 1
            elif result.decision == GovernanceDecision.BLOCK:
                self._stats["blocked"] += 1
            elif result.decision == GovernanceDecision.QUARANTINE:
                self._stats["quarantined"] += 1
            elif result.decision == GovernanceDecision.ESCALATE:
                self._stats["escalated"] += 1

        # Audit log entry
        self._audit_result(target, result)

        return result

    def _audit_result(self, target: ValidationTarget, result: ValidationResult) -> None:
        """Create audit log entry with hash chain."""
        audit_entry = {
            "audit_id": f"audit-{uuid.uuid4().hex[:12]}",
            "target_id": target.target_id,
            "target_type": target.target_type.value,
            "decision": result.decision.value,
            "violation_count": len(result.violations),
            "violations": [
                {
                    "policy_id": v.policy_id,
                    "rule_id": v.rule_id,
                    "severity": v.severity.value,
                    "description": v.description,
                    "domain": v.domain.value,
                }
                for v in result.violations
            ],
            "checked_domains": [d.value for d in result.checked_domains],
            "timestamp": result.timestamp,
            "prev_hash": self._audit_hash,
        }

        # Compute new hash
        content = f"{audit_entry['prev_hash']}{audit_entry['audit_id']}{audit_entry['target_id']}{audit_entry['decision']}{audit_entry['violation_count']}{audit_entry['timestamp']}"
        audit_entry["audit_hash"] = hashlib.sha256(content.encode()).hexdigest()
        self._audit_hash = audit_entry["audit_hash"]

        self._audit_log.append(audit_entry)

    def get_audit_log(self, since: Optional[int] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get audit log entries."""
        with self._lock:
            entries = self._audit_log
            if since:
                entries = [e for e in entries if e["timestamp"] >= since]
            return entries[-limit:]

    def get_current_hash(self) -> str:
        """Get current audit hash chain head."""
        return self._audit_hash

    def verify_audit_chain(self) -> bool:
        """Verify integrity of the audit hash chain."""
        with self._lock:
            prev_hash = "0" * 64
            for entry in self._audit_log:
                content = f"{prev_hash}{entry['audit_id']}{entry['target_id']}{entry['decision']}{entry['violation_count']}{entry['timestamp']}"
                expected = hashlib.sha256(content.encode()).hexdigest()
                if entry["audit_hash"] != expected:
                    return False
                if entry["prev_hash"] != prev_hash:
                    return False
                prev_hash = entry["audit_hash"]
        return True

    def get_stats(self) -> Dict[str, int]:
        """Get engine statistics."""
        with self._lock:
            return self._stats.copy()

    def reload_config(self, config: Dict[str, Any]) -> None:
        """Hot-reload configuration."""
        with self._lock:
            self.config = config
            # Detectors should handle their own config reload
            for detector in self._detectors:
                if hasattr(detector, "reload_config"):
                    detector.reload_config(config.get(detector.policy_id, {}))