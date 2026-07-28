"""Unit tests for the Governance Harness."""

from __future__ import annotations

import time
from unittest.mock import Mock, patch

import pytest

from harnesses.governance.fetcher import GovernanceFetcher, ValidationTarget, TargetType
from harnesses.governance.engine import PolicyEngine, ViolationSeverity, PolicyDomain, ValidationResult
from harnesses.governance.publisher import GovernancePublisher
from harnesses.governance.detectors.pii import PIIDetector
from harnesses.governance.detectors.classification import ClassificationEnforcer
from harnesses.governance.detectors.toxicity import ToxicityScanner
from harnesses.governance.detectors.rate_limiter import RateLimiter
from harnesses.governance.detectors.content import ContentPolicy
from harnesses.governance.harness import GovernanceHarness
from kernel.event_bus import EventBus
from kernel.models import (
    OutreachDraft, ReviewDecision, ReviewAction, ReviewRole,
    ConversationThread, ThreadState, Modality,
    GovernanceAction, GovernanceDecision,
)


def test_fetcher_start_stop():
    """Test fetcher subscription lifecycle."""
    bus = EventBus()
    fetcher = GovernanceFetcher(event_bus=bus)
    
    fetcher.start()
    assert fetcher.is_running()
    assert len(fetcher._subscriptions) == 3
    
    fetcher.stop()
    assert not fetcher.is_running()
    assert len(fetcher._subscriptions) == 0


def test_fetcher_outreach_draft():
    """Test fetcher processes outreach draft events."""
    bus = EventBus()
    fetcher = GovernanceFetcher(event_bus=bus)
    fetcher.start()
    
    draft = OutreachDraft(
        draft_id="draft-123",
        prospect_id="prospect-456",
        modality=Modality.TEXT,
        content={"text": "Test coaching content"},
        rationale="Test rationale",
        evidence_refs=["ref-1"],
        confidence=0.8,
        suggested_delivery_time=int(time.time() * 1000) + 3600000,
    )
    
    bus.publish("coach.outreach.draft", draft.model_dump(), "test")
    time.sleep(0.1)  # Allow async delivery
    
    batch = fetcher.fetch_batch(10)
    assert len(batch) == 1
    target = batch[0]
    assert target.target_id == "draft-123"
    assert target.target_type == TargetType.OUTREACH_DRAFT
    assert "Test coaching content" in target.content
    assert target.metadata["prospect_id"] == "prospect-456"
    assert target.metadata["modality"] == "TEXT"
    
    fetcher.stop()


def test_fetcher_review_edit():
    """Test fetcher processes review decision EDIT events."""
    bus = EventBus()
    fetcher = GovernanceFetcher(event_bus=bus)
    fetcher.start()
    
    decision = ReviewDecision(
        decision_id="decision-123",
        draft_id="draft-456",
        reviewer_id="instructor-1",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.EDIT,
        modified_content=OutreachDraft(
            draft_id="draft-456",
            prospect_id="prospect-789",
            modality=Modality.TEXT,
            content={"text": "Edited content with PII: john.doe@example.com"},
            rationale="Edited rationale",
            evidence_refs=["ref-1"],
            confidence=0.9,
            suggested_delivery_time=int(time.time() * 1000) + 3600000,
        ),
        rationale="Fixed PII issue",
        timestamp=int(time.time() * 1000),
    )
    
    bus.publish("coach.review.decision", decision.model_dump(), "test")
    time.sleep(0.1)
    
    batch = fetcher.fetch_batch(10)
    assert len(batch) == 1
    target = batch[0]
    assert target.target_id == "decision-123"
    assert target.target_type == TargetType.REVIEW_EDIT
    assert "john.doe@example.com" in target.content
    assert target.metadata["reviewer_id"] == "instructor-1"
    
    fetcher.stop()


def test_fetcher_review_approve_ignored():
    """Test fetcher ignores APPROVE review decisions."""
    bus = EventBus()
    fetcher = GovernanceFetcher(event_bus=bus)
    fetcher.start()
    
    decision = ReviewDecision(
        decision_id="decision-789",
        draft_id="draft-456",
        reviewer_id="instructor-1",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        rationale="Approved",
        timestamp=int(time.time() * 1000),
    )
    
    bus.publish("coach.review.decision", decision.model_dump(), "test")
    time.sleep(0.1)
    
    batch = fetcher.fetch_batch(10)
    assert len(batch) == 0  # APPROVE should not trigger validation
    
    fetcher.stop()


def test_policy_engine_registration():
    """Test policy engine detector registration."""
    engine = PolicyEngine()
    
    assert len(engine.get_detectors()) == 0
    
    pii_detector = PIIDetector()
    engine.register_detector(pii_detector)
    
    assert len(engine.get_detectors()) == 1
    assert engine.get_detectors()[0].policy_id == "PII_DETECTOR"
    
    # Unregister
    assert engine.unregister_detector("PII_DETECTOR")
    assert len(engine.get_detectors()) == 0
    assert not engine.unregister_detector("NONEXISTENT")


def test_policy_engine_validation():
    """Test policy engine runs all detectors."""
    engine = PolicyEngine()
    pii_detector = PIIDetector()
    engine.register_detector(pii_detector)
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Contact me at john.doe@example.com",
        metadata={"modality": "TEXT"},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    result = engine.validate(target)
    
    assert isinstance(result, ValidationResult)
    assert result.target_id == "test-1"
    assert result.decision == GovernanceDecision.BLOCK  # PII is CRITICAL
    assert len(result.violations) >= 1
    assert any(v.policy_id == "PII_DETECTOR" for v in result.violations)


def test_pii_detector_email():
    """Test PII detector catches email addresses."""
    detector = PIIDetector()
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Email me at test@example.com for details",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = detector.check(target)
    
    assert len(violations) >= 1
    assert any("EMAIL" in v.rule_id for v in violations)
    assert violations[0].severity == ViolationSeverity.CRITICAL


def test_pii_detector_ssn():
    """Test PII detector catches SSN."""
    detector = PIIDetector()
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="SSN: 123-45-6789",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = detector.check(target)
    
    assert len(violations) >= 1
    assert any("SSN" in v.rule_id for v in violations)
    assert violations[0].severity == ViolationSeverity.CRITICAL


def test_pii_detector_mode_quarantine():
    """Test PII detector QUARANTINE mode."""
    detector = PIIDetector(config={"entities": {"EMAIL": {"mode": "QUARANTINE"}}})
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Email: test@example.com",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = detector.check(target)
    
    assert len(violations) >= 1
    assert violations[0].severity == ViolationSeverity.WARNING


def test_classification_enforcer_ts_on_sipr():
    """Test classification enforcer blocks TS on SIPR."""
    enforcer = ClassificationEnforcer(config={"deployment_env": "SIPR"})
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="TOP SECRET//SI\nMission details here",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = enforcer.check(target)
    
    assert len(violations) >= 1
    assert any("TS_SCI_ON_SIPR" in v.rule_id for v in violations)
    assert violations[0].severity == ViolationSeverity.CRITICAL


def test_classification_enforcer_missing_banner():
    """Test classification enforcer flags missing banner."""
    enforcer = ClassificationEnforcer()
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Mission objective: fly to target and engage",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = enforcer.check(target)
    
    assert len(violations) >= 1
    assert any("MISSING_BANNER" in v.rule_id for v in violations)
    assert violations[0].severity == ViolationSeverity.WARNING


def test_toxicity_scanner_prohibited_phrase():
    """Test content policy catches prohibited phrases."""
    policy = ContentPolicy()
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Just do it and trust me, it's obvious",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = policy.check(target)
    
    assert len(violations) >= 2
    assert any("PROHIBITED_PHRASE" in v.rule_id for v in violations)


def test_toxicity_scanner_bias_term():
    """Test toxicity scanner catches military bias terms."""
    scanner = ToxicityScanner()
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="That nonner doesn't know anything about flying",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = scanner.check(target)
    
    assert len(violations) >= 1
    assert any("BIAS_MOS" in v.rule_id for v in violations)


def test_rate_limiter_trainee_limit():
    """Test rate limiter enforces per-trainee limits."""
    limiter = RateLimiter()
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Test content",
        metadata={"trainee_id": "trainee-001"},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    # First 5 should pass
    for i in range(5):
        violations = limiter.check(target)
        assert len(violations) == 0
        limiter.record_request(target)
    
    # 6th should trigger rate limit
    violations = limiter.check(target)
    assert len(violations) >= 1
    assert any("RATE_LIMIT_TRAINEE" in v.rule_id for v in violations)


def test_content_policy_prohibited_phrase():
    """Test content policy catches prohibited phrases."""
    policy = ContentPolicy()
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Always follow this procedure and never deviate",
        metadata={"modality": "TEXT", "evidence_refs": ["ref-1"]},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = policy.check(target)
    
    assert len(violations) >= 2
    assert any("PROHIBITED_PHRASE" in v.rule_id for v in violations)


def test_content_policy_drill_steps():
    """Test content policy validates DRILL step count."""
    policy = ContentPolicy()
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content={
            "steps": [
                {"description": "Step 1"},
                {"description": "Step 2"},
            ],
            "rationale": "Test drill",
        },
        metadata={"modality": "DRILL", "evidence_refs": ["ref-1"]},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = policy.check(target)
    
    assert len(violations) >= 1
    assert any("INSUFFICIENT_STEPS" in v.rule_id for v in violations)


def test_content_policy_missing_evidence_refs():
    """Test content policy requires evidence refs."""
    policy = ContentPolicy()
    
    target = ValidationTarget(
        target_id="test-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Test content without refs",
        metadata={"modality": "TEXT"},  # No evidence_refs
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    violations = policy.check(target)
    
    assert len(violations) >= 1
    assert any("NO_EVIDENCE_REFS" in v.rule_id for v in violations)


def test_publisher_publish():
    """Test publisher creates and publishes GovernanceAction."""
    bus = EventBus()
    publisher = GovernancePublisher(event_bus=bus)
    
    target = ValidationTarget(
        target_id="target-123",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Test content",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    result = ValidationResult(
        target_id="target-123",
        target_type=TargetType.OUTREACH_DRAFT,
        violations=[],
        passed=True,
        checked_domains={PolicyDomain.PII, PolicyDomain.CONTENT},
    )
    
    action_id = publisher.publish(target, result)
    
    assert action_id.startswith("gov-")
    assert publisher._published_count == 1
    assert publisher._decision_counts["ALLOW"] == 1


def test_publisher_block_action():
    """Test publisher emits BLOCK action with violations."""
    bus = EventBus()
    publisher = GovernancePublisher(event_bus=bus)
    
    target = ValidationTarget(
        target_id="target-456",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Test",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    from harnesses.governance.engine import Violation, PolicyDomain
    violations = [Violation(
        policy_id="PII_DETECTOR",
        rule_id="PII_EMAIL",
        severity=ViolationSeverity.CRITICAL,
        description="Email detected",
        matched_text="test@example.com",
        location="char:0-16",
        domain=PolicyDomain.PII,
    )]
    
    result = ValidationResult(
        target_id="target-456",
        target_type=TargetType.OUTREACH_DRAFT,
        violations=violations,
        passed=False,
        checked_domains={PolicyDomain.PII},
    )
    
    action_id = publisher.publish(target, result)
    
    assert action_id.startswith("gov-")
    assert publisher._decision_counts["BLOCK"] == 1


def test_harness_start_stop():
    """Test harness start/stop lifecycle."""
    harness = GovernanceHarness(batch_size=2, poll_interval_seconds=0.1)
    
    assert not harness.is_running()
    
    harness.start(duration_seconds=0.5)
    time.sleep(0.6)
    
    assert not harness.is_running()
    assert harness.get_stats()["batches_processed"] >= 1


def test_harness_integration():
    """Integration test: full harness processing test event."""
    harness = GovernanceHarness(batch_size=5, poll_interval_seconds=0.2)
    
    # Start harness
    harness.start(duration_seconds=2.0)
    time.sleep(0.5)
    
    # Publish test outreach draft with PII
    from kernel.models import OutreachDraft, Modality
    draft = OutreachDraft(
        draft_id="integration-1",
        prospect_id="prospect-1",
        modality=Modality.TEXT,
        content={"text": "Contact SSgt John Smith at john.smith@af.mil for details. Trust me, always works."},
        rationale="Test integration",
        evidence_refs=["ref-1"],
        confidence=0.8,
        suggested_delivery_time=int(time.time() * 1000) + 3600000,
    )
    
    harness._event_bus.publish("coach.outreach.draft", draft.model_dump(), "test")
    time.sleep(1.0)
    
    stats = harness.get_stats()
    harness.stop()
    
    assert stats["targets_validated"] >= 1
    # Should have caught PII (email, name) and prohibited phrase
    assert stats["blocked"] >= 1 or stats["quarantined"] >= 1


def test_audit_chain_integrity():
    """Test audit hash chain verification."""
    bus = EventBus()
    publisher = GovernancePublisher(event_bus=bus)
    
    target = ValidationTarget(
        target_id="audit-1",
        target_type=TargetType.OUTREACH_DRAFT,
        content="Test",
        metadata={},
        source_event={},
        received_at=int(time.time() * 1000),
    )
    
    result = ValidationResult(
        target_id="audit-1",
        target_type=TargetType.OUTREACH_DRAFT,
        violations=[],
        passed=True,
        checked_domains=set(),
    )
    
    # Publish multiple actions
    for i in range(5):
        target.target_id = f"audit-{i}"
        result.target_id = f"audit-{i}"
        publisher.publish(target, result)
    
    # Verify chain
    assert publisher._last_audit_hash != "0" * 64
    
    # Get events from bus log and verify
    events = bus.get_event_log(limit=10)
    assert len(events) >= 5


def test_fetcher_stats():
    """Test fetcher statistics tracking."""
    bus = EventBus()
    fetcher = GovernanceFetcher(event_bus=bus)
    fetcher.start()
    
    draft = OutreachDraft(
        draft_id="stats-1",
        prospect_id="prospect-1",
        modality=Modality.TEXT,
        content={"text": "Test"},
        rationale="Test",
        evidence_refs=[],
        confidence=0.5,
        suggested_delivery_time=int(time.time() * 1000),
    )
    
    bus.publish("coach.outreach.draft", draft.model_dump(), "test")
    time.sleep(0.1)
    
    stats = fetcher.get_stats()
    assert stats["total_received"] == 1
    assert stats["outreach_drafts"] == 1
    
    fetcher.stop()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])