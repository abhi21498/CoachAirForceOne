"""
Tests for the Human Review Harness.
"""

import time
from unittest.mock import Mock, patch

import pytest

from harnesses.human_review.fetcher import HumanReviewFetcher
from harnesses.human_review.reviewer import HumanReviewReviewer
from harnesses.human_review.governor import HumanReviewGovernanceValidator
from harnesses.human_review.publisher import HumanReviewPublisher
from harnesses.human_review.harness import HumanReviewHarness
from kernel.models import (
    OutreachDraft,
    ProspectCandidate,
    ResearchPack,
    generate_id,
    Modality,
    ReviewDecision,
    ReviewAction,
    ReviewRole,
)


def test_fetcher_initialization():
    """Test that the fetcher initializes with default draft count."""
    f = HumanReviewFetcher()
    assert f.draft_count == 10  # default


def test_fetcher_fetch_batch():
    """Test that the fetcher returns a batch of outreach drafts."""
    f = HumanReviewFetcher()
    batch = f.fetch_batch(batch_size=5)
    assert len(batch) == 5
    for draft in batch:
        assert isinstance(draft, OutreachDraft)
        assert hasattr(draft, 'prospect_id')
        assert hasattr(draft, 'modality')
        assert hasattr(draft, 'content')
        assert hasattr(draft, 'rationale')
        assert hasattr(draft, 'evidence_refs')
        assert hasattr(draft, 'confidence')
        assert hasattr(draft, 'suggested_delivery_time')
        assert hasattr(draft, 'metadata')


def test_reviewer_initialization():
    """Test that the reviewer initializes."""
    r = HumanReviewReviewer(reviewer_id="reviewer_001")
    assert isinstance(r, HumanReviewReviewer)
    assert r.reviewer_id == "reviewer_001"
    assert r.role == ReviewRole.INSTRUCTOR


def test_reviewer_review():
    """Test that the reviewer returns a ReviewDecision."""
    r = HumanReviewReviewer(reviewer_id="reviewer_001")
    # Create a simple draft for testing
    draft = OutreachDraft(
        prospect_id="prospect-123",
        modality=Modality.TEXT,
        content={"text": "Test outreach", "drill_steps": None, "checklist_items": None},
        rationale="Test rationale",
        evidence_refs=[],
        confidence=0.8,
        suggested_delivery_time=0,
        metadata={},
    )
    decision = r.review(draft)
    assert isinstance(decision, ReviewDecision)
    assert decision.draft_id == draft.draft_id  # The reviewer sets draft_id to the draft's draft_id
    assert decision.reviewer_id == "reviewer_001"
    assert decision.role == ReviewRole.INSTRUCTOR
    assert decision.action in [ReviewAction.APPROVE, ReviewAction.EDIT, ReviewAction.REJECT, ReviewAction.DEFER]
    assert isinstance(decision.rationale, str)
    assert len(decision.rationale) > 0
    assert isinstance(decision.timestamp, int)


def test_governor_initialization():
    """Test that the governor initializes."""
    g = HumanReviewGovernanceValidator()
    assert isinstance(g, HumanReviewGovernanceValidator)
    assert g.clearance_probability == 0.8  # default


def test_governor_validate():
    """Test that the validator returns a tuple (bool, list)."""
    g = HumanReviewGovernanceValidator()
    content = {"text": "Test content", "drill_steps": None, "checklist_items": None}
    modality = Modality.TEXT
    is_cleared, violations = g.validate(content, modality)
    assert isinstance(is_cleared, bool)
    assert isinstance(violations, list)
    for v in violations:
        assert "type" in v
        assert "message" in v
        assert "severity" in v


def test_publisher_initialization():
    """Test that the publisher initializes with an event bus."""
    p = HumanReviewPublisher()
    assert p.event_bus is not None
    assert p.publisher_id == "human_review_harness"


def test_publisher_publish():
    """Test that the publisher can publish a review decision."""
    p = HumanReviewPublisher()
    # Create a minimal ReviewDecision
    decision = ReviewDecision(
        decision_id="decision-123",
        draft_id="draft-123",
        reviewer_id="reviewer-001",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        rationale="Test rationale",
        timestamp=1234567890,
        audit_hash="",  # Will be filled by publisher
    )
    # We'll let the publisher compute the hash
    event_id = p.publish(decision)
    assert isinstance(event_id, str)
    assert event_id.startswith("evt-")
    # Check that the audit_hash was set
    assert decision.audit_hash != ""
    stats = p.get_stats()
    assert stats["published"] == 1


def test_harness_initialization():
    """Test that the harness initializes with default components."""
    h = HumanReviewHarness()
    assert isinstance(h.fetcher, HumanReviewFetcher)
    assert isinstance(h.reviewer, HumanReviewReviewer)
    assert isinstance(h.governor, HumanReviewGovernanceValidator)
    assert isinstance(h.publisher, HumanReviewPublisher)
    assert isinstance(h.event_bus, type(h.event_bus))  # EventBus instance


def test_harness_start_stop():
    """Test that the harness can be started and stopped."""
    h = HumanReviewHarness()
    assert not h.is_running()
    h.start(duration_seconds=0.1)  # Run for a short duration
    # Give it a moment to start
    time.sleep(0.05)
    assert h.is_running()
    # Wait for it to finish
    time.sleep(0.2)
    # After the duration, it should have stopped
    assert not h.is_running()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])