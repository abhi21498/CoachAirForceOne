"""
Tests for the Conversation Management Harness.
"""

import time
from unittest.mock import Mock, patch

import pytest

from harnesses.conversation_management.harness import ConversationHarness
from harnesses.conversation_management.fetcher import ConversationFetcher
from harnesses.conversation_management.factory import ThreadFactory
from harnesses.conversation_management.delivery import DeliveryManager
from harnesses.conversation_management.statemachine import ConversationStateMachine
from harnesses.conversation_management.actionmanager import ActionManager
from harnesses.conversation_management.qamanager import QAManager
from harnesses.conversation_management.publisher import ConversationPublisher
from kernel.models import (
    ConversationThread,
    OutreachDraft,
    ReviewDecision,
    Modality,
    ReviewAction,
    ReviewRole,
    ThreadState,
    generate_id,
    now_ms,
)


def test_harness_initialization():
    """Test that the harness initializes with default components."""
    h = ConversationHarness()
    assert isinstance(h.fetcher, ConversationFetcher)
    assert isinstance(h.factory, ThreadFactory)
    assert isinstance(h.delivery_manager, DeliveryManager)
    assert isinstance(h.action_manager, ActionManager)
    assert isinstance(h.qa_manager, QAManager)
    assert isinstance(h.publisher, ConversationPublisher)
    assert not h.is_running()


def test_harness_start_stop():
    """Test that the harness can be started and stopped."""
    h = ConversationHarness(check_interval=0.01)  # Small interval for quick testing
    assert not h.is_running()
    print(f"Before start: running={h.is_running()}")
    h.start(duration_seconds=0.1)  # Run for a short duration
    # Give it a moment to start
    time.sleep(0.05)
    print(f"After 0.05s: running={h.is_running()}, thread alive={h._thread.is_alive() if h._thread else None}")
    time.sleep(0.2)
    print(f"After 0.25s: running={h.is_running()}, thread alive={h._thread.is_alive() if h._thread else None}")
    # After the duration, it should have stopped
    assert not h.is_running()


def test_fetcher_initialization():
    """Test that the fetcher initializes with default decision count."""
    f = ConversationFetcher()
    assert f.decision_count == 10  # default


def test_fetcher_fetch_batch():
    """Test that the fetcher returns a batch of decision-draft pairs."""
    f = ConversationFetcher()
    batch = f.fetch_batch(batch_size=5)
    assert len(batch) == 5
    for decision, draft in batch:
        assert isinstance(decision, ReviewDecision)
        assert isinstance(draft, OutreachDraft)
        assert hasattr(decision, 'decision_id')
        assert hasattr(decision, 'draft_id')
        assert hasattr(decision, 'reviewer_id')
        assert hasattr(decision, 'action')
        assert hasattr(decision, 'rationale')
        assert hasattr(decision, 'timestamp')
        assert hasattr(draft, 'draft_id')
        assert hasattr(draft, 'prospect_id')
        assert hasattr(draft, 'modality')
        assert hasattr(draft, 'content')
        assert hasattr(draft, 'rationale')
        assert hasattr(draft, 'evidence_refs')
        assert hasattr(draft, 'confidence')
        assert hasattr(draft, 'suggested_delivery_time')
        assert hasattr(draft, 'metadata')


def test_factory_initialization():
    """Test that the factory initializes."""
    f = ThreadFactory()
    assert isinstance(f, ThreadFactory)


def test_factory_create_thread():
    """Test that the factory creates a thread from a decision and draft."""
    f = ThreadFactory()
    # Create a mock decision and draft
    decision = ReviewDecision(
        decision_id=f"decision-{generate_id()[:8]}",
        draft_id=f"draft-{generate_id()[:8]}",
        reviewer_id=f"reviewer-{generate_id()[:8]}",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        modified_content=None,
        rationale="Test rationale",
        timestamp=now_ms(),
        audit_hash="",
    )
    draft = OutreachDraft(
        draft_id=decision.draft_id,
        prospect_id=f"prospect-{generate_id()[:8]}",
        modality=Modality.TEXT,
        content={"text": "Sample feedback"},
        rationale="Test rationale",
        evidence_refs=[],
        confidence=0.8,
        suggested_delivery_time=now_ms(),
        metadata={},
    )
    thread = f.create_thread(decision, draft)
    assert isinstance(thread, ConversationThread)
    assert thread.draft_id == draft.draft_id
    assert thread.prospect_id == draft.prospect_id
    assert thread.state == ThreadState.PENDING_DELIVERY
    assert thread.created_at is not None
    assert thread.actions is not None
    assert isinstance(thread.actions, list)


def test_delivery_manager_initialization():
    """Test that the delivery manager initializes."""
    dm = DeliveryManager()
    assert isinstance(dm, DeliveryManager)
    assert dm.success_probability == 0.95  # default


def test_delivery_manager_deliver():
    """Test that the delivery manager can simulate delivery."""
    dm = DeliveryManager(success_probability=1.0)  # Always succeed
    # We need a thread to deliver
    from harnesses.conversation_management.factory import ThreadFactory
    f = ThreadFactory()
    decision = ReviewDecision(
        decision_id=f"decision-{generate_id()[:8]}",
        draft_id=f"draft-{generate_id()[:8]}",
        reviewer_id=f"reviewer-{generate_id()[:8]}",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        modified_content=None,
        rationale="Test",
        timestamp=now_ms(),
        audit_hash="",
    )
    draft = OutreachDraft(
        draft_id=decision.draft_id,
        prospect_id=f"prospect-{generate_id()[:8]}",
        modality=Modality.TEXT,
        content={"text": "Test"},
        rationale="Test",
        evidence_refs=[],
        confidence=0.8,
        suggested_delivery_time=now_ms(),
        metadata={},
    )
    thread = f.create_thread(decision, draft)
    success, receipt = dm.deliver(thread)
    assert success is True
    assert receipt is not None
    assert "delivery_id" in receipt
    assert "timestamp" in receipt
    # Check that stats were updated
    stats = dm.get_stats()
    assert stats["attempts"] >= 1
    assert stats["successes"] >= 1


def test_statemachine_transition():
    """Test that the state machine transitions correctly."""
    sm = ConversationStateMachine()
    # Create a thread in PENDING_DELIVERY
    from harnesses.conversation_management.factory import ThreadFactory
    f = ThreadFactory()
    decision = ReviewDecision(
        decision_id=f"decision-{generate_id()[:8]}",
        draft_id=f"draft-{generate_id()[:8]}",
        reviewer_id=f"reviewer-{generate_id()[:8]}",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        modified_content=None,
        rationale="Test",
        timestamp=now_ms(),
        audit_hash="",
    )
    draft = OutreachDraft(
        draft_id=decision.draft_id,
        prospect_id=f"prospect-{generate_id()[:8]}",
        modality=Modality.TEXT,
        content={"text": "Test"},
        rationale="Test",
        evidence_refs=[],
        confidence=0.8,
        suggested_delivery_time=now_ms(),
        metadata={},
    )
    thread = f.create_thread(decision, draft)
    assert thread.state == ThreadState.PENDING_DELIVERY
    # Apply DELIVERY_RECEIPT event
    new_state, desc = sm.transition(thread, "DELIVERY_RECEIPT", {"timestamp": now_ms()})
    assert new_state == ThreadState.DELIVERED
    assert thread.state == ThreadState.DELIVERED
    assert "DELIVERED" in desc
    # Apply TRAINEE_ACK
    new_state, desc = sm.transition(thread, "TRAINEE_ACK", {"timestamp": now_ms()})
    assert new_state == ThreadState.ACKNOWLEDGED
    assert thread.state == ThreadState.ACKNOWLEDGED
    assert "ACKNOWLEDGED" in desc
    # Check that there are actions (since we used TEXT modality, there should be one READ action)
    assert len(thread.actions) > 0
    # Apply CHECK_ACTIONS (should go to ACTION_PENDING because there are actions)
    new_state, desc = sm.transition(thread, "CHECK_ACTIONS")
    assert new_state == ThreadState.ACTION_PENDING
    assert thread.state == ThreadState.ACTION_PENDING
    # Simulate completing the action
    for action in thread.actions:
        action["status"] = "COMPLETED"
        action["completed_at"] = now_ms()
    # Apply ACTION_COMPLETED (should go to COMPLETED)
    new_state, desc = sm.transition(thread, "ACTION_COMPLETED")
    assert new_state == ThreadState.COMPLETED
    assert thread.state == ThreadState.COMPLETED
    # Finally, close the thread
    new_state, desc = sm.transition(thread, "CLOSE_THREAD")
    assert new_state == ThreadState.CLOSED
    assert thread.state == ThreadState.CLOSED


def test_action_manager_initialization():
    """Test that the action manager initializes."""
    am = ActionManager()
    assert isinstance(am, ActionManager)


def test_qamanager_initialization():
    """Test that the QA manager initializes."""
    qam = QAManager()
    assert isinstance(qam, QAManager)


def test_publisher_initialization():
    """Test that the publisher initializes with an event bus."""
    p = ConversationPublisher()
    assert isinstance(p, ConversationPublisher)
    assert p.event_bus is not None
    assert p.publisher_id == "conversation_management_harness"


def test_publisher_publish_thread_created():
    """Test that the publisher can publish a thread.created event."""
    p = ConversationPublisher()
    # Create a minimal thread, draft, and decision
    from harnesses.conversation_management.factory import ThreadFactory
    f = ThreadFactory()
    decision = ReviewDecision(
        decision_id=f"decision-{generate_id()[:8]}",
        draft_id=f"draft-{generate_id()[:8]}",
        reviewer_id=f"reviewer-{generate_id()[:8]}",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        modified_content=None,
        rationale="Test",
        timestamp=now_ms(),
        audit_hash="",
    )
    draft = OutreachDraft(
        draft_id=decision.draft_id,
        prospect_id=f"prospect-{generate_id()[:8]}",
        modality=Modality.TEXT,
        content={"text": "Test"},
        rationale="Test",
        evidence_refs=[],
        confidence=0.8,
        suggested_delivery_time=now_ms(),
        metadata={},
    )
    thread = f.create_thread(decision, draft)
    try:
        event_id = p.publish_thread_created(thread, draft, decision)
        assert isinstance(event_id, str)
        assert event_id.startswith("evt-")
        stats = p.get_stats()
        assert stats["published"] == 1
    except Exception as e:
        pytest.fail(f"Publishing failed: {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])