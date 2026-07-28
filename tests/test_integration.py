"""Integration tests for end-to-end harness pipeline."""

from __future__ import annotations

import time

import pytest

from kernel.event_bus import EventBus, EventTopics
from kernel.models import (
    SignalEvent, EventType, AnomalyType, DataQuality,
    ProspectCandidate, Modality,
    ResearchPack, ClassificationLevel,
    OutreachDraft, ReviewDecision, ReviewAction, ReviewRole,
    ConversationThread, ThreadState,
    LearningEvent, UpdateType,
    GovernanceAction, GovernanceDecision,
)
from kernel.service_registry import ServiceRegistry


def test_shared_event_bus():
    """Test that EventBus can be shared and events propagate."""
    bus = EventBus()
    
    received = []
    def handler(payload):
        received.append(payload)
    
    sub_id = bus.subscribe("test.topic", "test_subscriber", handler)
    
    event_id = bus.publish("test.topic", {"message": "hello"}, "test_publisher")
    
    time.sleep(0.1)  # Allow async delivery
    
    assert len(received) == 1
    assert received[0]["message"] == "hello"
    
    bus.unsubscribe(sub_id)


def test_service_registry_registration():
    """Test service registration and discovery."""
    registry = ServiceRegistry()
    
    # Register a service
    metadata = registry.register_service(
        service_id="test_service_1",
        name="Test Service",
        version="1.0.0",
        endpoint="http://localhost:8001",
        health_endpoint="http://localhost:8001/health",
        schemas={"test.topic": "TestSchema v1"},
        capabilities=["test_capability"],
    )
    
    assert metadata.service_id == "test_service_1"
    assert metadata.name == "Test Service"
    
    # Discover the service
    discovered = registry.discover_service("Test Service")
    assert discovered is not None
    assert discovered.service_id == "test_service_1"
    
    # Discover by capability
    capable = registry.discover_by_capability("test_capability")
    assert len(capable) == 1
    assert capable[0].service_id == "test_service_1"
    
    registry.close()


def test_event_topic_constants():
    """Test that all expected event topics are defined."""
    topics = EventTopics.all()
    
    expected_topics = [
        "coach.signal.raw",
        "coach.signal.detected", 
        "coach.prospect.candidate",
        "coach.research.pack",
        "coach.outreach.draft",
        "coach.review.decision",
        "coach.conversation.update",
        "coach.learning.event",
        "coach.governance.action",
        "coach.governance.cleared",
        "coach.governance.validation_request",
    ]
    
    for expected in expected_topics:
        assert expected in topics, f"Missing topic: {expected}"


def test_signal_event_creation():
    """Test SignalEvent model creation."""
    signal = SignalEvent(
        timestamp=int(time.time() * 1000),
        source_id="test_source",
        event_type=EventType.RAW,
        payload={"value": b"test_bytes"},
        evidence_refs=["ref1"],
        data_quality=DataQuality.NOMINAL,
    )
    
    assert signal.source_id == "test_source"
    assert signal.event_type == EventType.RAW
    assert signal.payload["value"] == b"test_bytes"


def test_prospect_candidate_creation():
    """Test ProspectCandidate model creation."""
    prospect = ProspectCandidate(
        signal_ids=["sig1"],
        trainee_id="trainee_1",
        competency_codes=["COMP_1"],
        focus_area="landing",
        score=0.85,
        impact=0.75,
        confidence=0.9,
        evidence_refs=["ref1"],
        recommended_modality=Modality.TEXT,
        suggested_delivery_time=int(time.time() * 1000) + 3600000,
    )
    
    assert prospect.trainee_id == "trainee_1"
    assert prospect.score == 0.85
    assert prospect.recommended_modality == Modality.TEXT


def test_governance_action_creation():
    """Test GovernanceAction model creation."""
    action = GovernanceAction(
        target_id="draft_123",
        target_type="OUTREACH_DRAFT",
        decision=GovernanceDecision.ALLOW,
        violations=[],
        policy_ids=["PII_DETECTOR"],
        timestamp=int(time.time() * 1000),
    )
    
    assert action.target_id == "draft_123"
    assert action.decision == GovernanceDecision.ALLOW
    assert action.policy_ids == ["PII_DETECTOR"]


def test_learning_event_creation():
    """Test LearningEvent model creation."""
    event = LearningEvent(
        thread_id="thread_1",
        prospect_id="prospect_1",
        focus_area="landing",
        reward=0.75,
        reward_components={"score_delta": 0.5, "safety": 0.25},
        triggered_update=UpdateType.PROMPT_VERSION,
        update_details={"new_version": "v2.0"},
        confidence=0.8,
    )
    
    assert event.thread_id == "thread_1"
    assert event.reward == 0.75
    assert event.triggered_update == UpdateType.PROMPT_VERSION


def test_conversation_thread_creation():
    """Test ConversationThread model creation."""
    thread = ConversationThread(
        prospect_id="prospect_1",
        trainee_id="trainee_1",
        ip_id="ip_1",
        draft_id="draft_1",
        state=ThreadState.PENDING_DELIVERY,
        created_at=int(time.time() * 1000),
        actions=[{"action": "read"}],
        qa_pairs=[{"question": "Q1", "answer": "A1"}],
    )
    
    assert thread.prospect_id == "prospect_1"
    assert thread.state == ThreadState.PENDING_DELIVERY
    assert len(thread.actions) == 1


def test_research_pack_creation():
    """Test ResearchPack model creation."""
    pack = ResearchPack(
        prospect_id="prospect_1",
        doctrine_refs=[{"title": "AFI 11-202", "section": "3.1"}],
        historical_refs=[{"case_id": "case_123"}],
        summary="Research summary",
        confidence=0.85,
        classification=ClassificationLevel.UNCLASSIFIED,
        evidence_refs=["ref1", "ref2"],
    )
    
    assert pack.prospect_id == "prospect_1"
    assert pack.confidence == 0.85
    assert pack.classification == ClassificationLevel.UNCLASSIFIED


def test_outreach_draft_creation():
    """Test OutreachDraft model creation."""
    draft = OutreachDraft(
        prospect_id="prospect_1",
        modality=Modality.TEXT,
        content={"text": "Coaching content here"},
        rationale="Rationale",
        evidence_refs=["ref1"],
        confidence=0.9,
        suggested_delivery_time=int(time.time() * 1000) + 3600000,
    )
    
    assert draft.prospect_id == "prospect_1"
    assert draft.modality == Modality.TEXT
    assert draft.content["text"] == "Coaching content here"


def test_review_decision_creation():
    """Test ReviewDecision model creation."""
    decision = ReviewDecision(
        draft_id="draft_1",
        reviewer_id="instructor_1",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        rationale="Approved",
        timestamp=int(time.time() * 1000),
    )
    
    assert decision.draft_id == "draft_1"
    assert decision.action == ReviewAction.APPROVE
    assert decision.role == ReviewRole.INSTRUCTOR


# Integration flow test (simplified - no full harness startup)
def test_end_to_end_event_flow():
    """Test that events can flow through all topics."""
    bus = EventBus()
    
    # Track events at each stage
    stage_events = {topic: [] for topic in EventTopics.all()}
    
    def make_handler(topic):
        def handler(payload):
            stage_events[topic].append(payload)
        return handler
    
    subs = []
    for topic in EventTopics.all():
        sub_id = bus.subscribe(topic, f"test_{topic}", make_handler(topic))
        subs.append(sub_id)
    
    # Simulate full pipeline flow
    pipeline_data = [
        (EventTopics.SIGNAL_RAW, SignalEvent(
            timestamp=int(time.time() * 1000),
            source_id="test",
            event_type=EventType.RAW,
            payload={},
            evidence_refs=[],
            data_quality=DataQuality.NOMINAL,
        )),
        (EventTopics.SIGNAL_DETECTED, SignalEvent(
                        timestamp=int(time.time() * 1000),
                        source_id="test",
                        event_type=EventType.ANOMALY,
                        anomaly_type=AnomalyType.EXCEEDANCE,
                        payload={},
                        evidence_refs=[],
                        data_quality=DataQuality.NOMINAL,
                    )),
        (EventTopics.PROSPECT_CANDIDATE, ProspectCandidate(
            signal_ids=["s1"], trainee_id="t1", competency_codes=["C1"],
            focus_area="landing", score=0.8, impact=0.7, confidence=0.9,
            evidence_refs=[], recommended_modality=Modality.TEXT,
            suggested_delivery_time=int(time.time() * 1000) + 3600000,
        )),
        (EventTopics.RESEARCH_PACK, ResearchPack(
            prospect_id="p1", doctrine_refs=[], historical_refs=[],
            summary="summary", confidence=0.8, classification=ClassificationLevel.UNCLASSIFIED,
            evidence_refs=[],
        )),
        (EventTopics.OUTREACH_DRAFT, OutreachDraft(
            prospect_id="p1", modality=Modality.TEXT,
            content={"text": "coaching"}, rationale="rationale",
            evidence_refs=["ref1"], confidence=0.9,
            suggested_delivery_time=int(time.time() * 1000) + 3600000,
        )),
        (EventTopics.REVIEW_DECISION, ReviewDecision(
            draft_id="d1", reviewer_id="r1", role=ReviewRole.INSTRUCTOR,
            action=ReviewAction.APPROVE, rationale="approved",
            timestamp=int(time.time() * 1000),
        )),
        (EventTopics.CONVERSATION_UPDATE, ConversationThread(
            prospect_id="p1", trainee_id="t1", ip_id="i1", draft_id="d1",
            state=ThreadState.DELIVERED, created_at=int(time.time() * 1000),
            delivered_at=int(time.time() * 1000), actions=[], qa_pairs=[],
        )),
        (EventTopics.LEARNING_EVENT, LearningEvent(
            thread_id="th1", prospect_id="p1", focus_area="landing",
            reward=0.8, reward_components={}, triggered_update=UpdateType.NONE,
            update_details={}, confidence=0.7,
        )),
        (EventTopics.GOVERNANCE_ACTION, GovernanceAction(
            target_id="d1", target_type="OUTREACH_DRAFT",
            decision=GovernanceDecision.ALLOW, violations=[], policy_ids=["POL1"],
            timestamp=int(time.time() * 1000),
        )),
    ]
    
    for topic, event in pipeline_data:
        bus.publish(topic, event.model_dump(), "test_pipeline")
    
    time.sleep(0.2)  # Allow async delivery
    
    # Verify all stages received events
    for topic, _ in pipeline_data:
        assert len(stage_events[topic]) == 1, f"Topic {topic} did not receive event"
    
    # Cleanup
    for sub in subs:
        bus.unsubscribe(sub)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])