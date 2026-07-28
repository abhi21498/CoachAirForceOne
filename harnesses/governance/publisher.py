"""Governance Publisher - Publishes GovernanceAction events to the event bus."""

from __future__ import annotations

import hashlib
import time
import uuid
from typing import Any, Dict, List, Optional

from kernel.event_bus import EventBus
from kernel.models import GovernanceAction, GovernanceDecision
from harnesses.governance.engine import ValidationResult
from harnesses.governance.fetcher import ValidationTarget, TargetType


class GovernancePublisher:
    """
    Publishes governance validation results to the event bus.
    
    Emits `coach.governance.action` events with full audit trail.
    Maintains hash chain for audit integrity.
    """

    def __init__(
        self,
        event_bus: Optional[EventBus] = None,
        topic: str = "coach.governance.action",
    ):
        self._event_bus = event_bus or EventBus()
        self._topic = topic
        self._last_audit_hash = "0" * 64
        self._published_count = 0
        self._decision_counts: Dict[str, int] = {
            "ALLOW": 0,
            "BLOCK": 0,
            "QUARANTINE": 0,
            "ESCALATE": 0,
        }

    def publish(
        self,
        target: ValidationTarget,
        result: ValidationResult,
        reviewer_id: Optional[str] = None,
    ) -> str:
        """
        Create and publish a GovernanceAction event.
        
        Args:
            target: The validation target that was checked
            result: The validation result
            reviewer_id: Optional human reviewer ID for escalations
            
        Returns:
            The action_id of the published event
        """
        action_id = f"gov-{uuid.uuid4().hex[:12]}"
        timestamp = int(time.time() * 1000)
        
        # Convert violations to schema format
        violations = []
        for v in result.violations:
            violations.append({
                "policy_id": v.policy_id,
                "rule_id": v.rule_id,
                "severity": v.severity.value,
                "description": v.description,
                "matched_text": v.matched_text,
                "location": v.location,
            })

        # Build policy IDs list (unique)
        policy_ids = list(set(v.policy_id for v in result.violations))

        # Create GovernanceAction
        action = GovernanceAction(
            action_id=action_id,
            target_id=target.target_id,
            target_type=target.target_type.value,
            decision=result.decision,
            violations=violations,
            policy_ids=policy_ids,
            reviewer_id=reviewer_id,
            timestamp=timestamp,
            audit_hash="",  # Will be set below
        )

        # Compute audit hash with chain
        action.audit_hash = self._compute_audit_hash(action)

        # Publish to event bus
        self._event_bus.publish(self._topic, action.model_dump(), "governance-harness")

        # Update stats
        self._published_count += 1
        self._decision_counts[result.decision.value] += 1
        self._last_audit_hash = action.audit_hash

        return action_id

    def _compute_audit_hash(self, action: GovernanceAction) -> str:
        """Compute SHA-256 hash for audit chain."""
        # Include previous hash for chain integrity
        content = (
            f"{self._last_audit_hash}"
            f"{action.action_id}"
            f"{action.target_id}"
            f"{action.target_type}"
            f"{action.decision.value}"
            f"{len(action.violations)}"
            f"{action.timestamp}"
        )
        return hashlib.sha256(content.encode()).hexdigest()

    def publish_allow(
        self,
        target: ValidationTarget,
        reviewer_id: Optional[str] = None,
    ) -> str:
        """Convenience: publish an ALLOW action."""
        result = ValidationResult(
            target_id=target.target_id,
            target_type=target.target_type,
            violations=[],
            passed=True,
            checked_domains=set(),
        )
        return self.publish(target, result, reviewer_id)

    def publish_block(
        self,
        target: ValidationTarget,
        violations: List[Dict[str, Any]],
        policy_ids: List[str],
        reviewer_id: Optional[str] = None,
    ) -> str:
        """Convenience: publish a BLOCK action with violations."""
        # Create violations from dicts
        from harnesses.governance.engine import Violation, ViolationSeverity, PolicyDomain
        violation_objs = []
        for v in violations:
            violation_objs.append(Violation(
                policy_id=v.get("policy_id", "UNKNOWN"),
                rule_id=v.get("rule_id", "UNKNOWN"),
                severity=ViolationSeverity(v.get("severity", "CRITICAL")),
                description=v.get("description", ""),
                matched_text=v.get("matched_text", ""),
                location=v.get("location", ""),
                domain=PolicyDomain(v.get("domain", "CONTENT")),
            ))
        
        result = ValidationResult(
            target_id=target.target_id,
            target_type=target.target_type,
            violations=violation_objs,
            passed=False,
            checked_domains=set(),
        )
        return self.publish(target, result, reviewer_id)

    def get_stats(self) -> Dict[str, Any]:
        """Get publisher statistics."""
        return {
            "published_count": self._published_count,
            "decision_counts": self._decision_counts.copy(),
            "last_audit_hash": self._last_audit_hash,
            "topic": self._topic,
        }

    def verify_audit_chain(self, events: List[GovernanceAction]) -> bool:
        """
        Verify the audit hash chain for a list of events.
        Events must be in chronological order.
        """
        if not events:
            return True
        
        prev_hash = "0" * 64
        for action in events:
            content = (
                f"{prev_hash}"
                f"{action.action_id}"
                f"{action.target_id}"
                f"{action.target_type}"
                f"{action.decision.value}"
                f"{len(action.violations)}"
                f"{action.timestamp}"
            )
            expected = hashlib.sha256(content.encode()).hexdigest()
            if action.audit_hash != expected:
                return False
            if action.prev_hash != prev_hash and hasattr(action, 'prev_hash'):
                # If model has prev_hash field
                pass
            prev_hash = action.audit_hash
        
        return True

    @property
    def event_bus(self) -> EventBus:
        """Get the underlying event bus."""
        return self._event_bus

    @property
    def topic(self) -> str:
        """Get the publish topic."""
        return self._topic