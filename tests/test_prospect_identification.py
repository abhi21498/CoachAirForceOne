"""
Tests for the Prospect Identification Harness.
"""

import time
from unittest.mock import Mock, patch

import pytest

from harnesses.prospect_identification.fetcher import SignalEventFetcher, SignalEvent
from harnesses.prospect_identification.scorer import ProspectorScorer
from harnesses.prospect_identification.rank_filter import ProspectorRankFilter
from harnesses.prospect_identification.publisher import ProspectorPublisher
from harnesses.prospect_identification.harness import ProspectorHarness
from kernel.models import SignalEvent, EventType, AnomalyType, DataQuality, ProspectCandidate


def test_fetcher_initialization():
    """Test that the fetcher initializes with default sources."""
    f = SignalEventFetcher()
    assert len(f.sources) == 3
    assert f.sources[0]["id"] == "sim_001"


def test_fetcher_fetch_batch():
    """Test that the fetcher returns a batch of raw signals."""
    f = SignalEventFetcher()
    batch = f.fetch_batch(batch_size=5)
    assert len(batch) == 5
    for signal in batch:
        assert isinstance(signal, SignalEvent)
        assert hasattr(signal, 'timestamp')
        assert hasattr(signal, 'source_id')
        assert hasattr(signal, 'event_type')
        assert hasattr(signal, 'payload')


def test_scorer_initialization():
    """Test that the scorer initializes."""
    s = ProspectorScorer()
    # Just check that it's instantiated
    assert isinstance(s, ProspectorScorer)


def test_scorer_score_event():
    """Test that the scorer converts a SignalEvent to a ProspectCandidate."""
    s = ProspectorScorer()
    # Create a sample event with string keys in payload (as per model)
    event = SignalEvent(
        timestamp=1234567890,
        source_id="sim_001",
        event_type=EventType.ANOMALY,
        anomaly_type=AnomalyType.EXCEEDANCE,
        severity=3.0,
        payload={
            "metric_name": b"altitude",
            "raw_value": b"35000.0",
            "units": b"feet"
        },
        evidence_refs=[],
        data_quality=DataQuality.DEGRADED
    )
    prospect = s.score_event(event)
    # Check that we got a prospect
    assert isinstance(prospect, ProspectCandidate)
    assert prospect.signal_ids == [event.event_id]
    assert prospect.trainee_id == "trainee_001"
    assert prospect.competency_codes == ["ALTITUDE_CONTROL"]
    assert prospect.focus_area == "Altitude Maintenance"
    # Score should be severity * 20 = 3.0 * 20 = 60.0
    assert prospect.score == 60.0
    assert prospect.impact == 60.0
    # Confidence for DEGRADED should be 0.6
    assert prospect.confidence == 0.6
    # Recommend modality: score 60 > 40 -> CHECKLIST
    assert prospect.recommended_modality == "CHECKLIST"
    assert prospect.suggested_delivery_time == 0


def test_rank_filter_initialization():
    """Test that the rank filter initializes."""
    rf = ProspectorRankFilter()
    assert rf.ranking_criteria == "score"


def test_rank_filter_rank():
    """Test that the rank filter sorts prospects by score descending."""
    rf = ProspectorRankFilter()
    p1 = ProspectCandidate(
        signal_ids=["evt-1"],
        trainee_id="t1",
        competency_codes=["C1"],
        focus_area="F1",
        score=80.0,
        impact=70.0,
        confidence=0.9,
        evidence_refs=[],
        recommended_modality="TEXT",
        suggested_delivery_time=0
    )
    p2 = ProspectCandidate(
        signal_ids=["evt-2"],
        trainee_id="t2",
        competency_codes=["C2"],
        focus_area="F2",
        score=60.0,
        impact=90.0,
        confidence=0.7,
        evidence_refs=[],
        recommended_modality="DRILL",
        suggested_delivery_time=0
    )
    ranked = rf.rank([p1, p2], top_n=1)
    assert len(ranked) == 1
    assert ranked[0].score == 80.0  # higher score first


def test_publisher_initialization():
    """Test that the publisher initializes with an event bus."""
    p = ProspectorPublisher()
    assert p.event_bus is not None
    assert p.publisher_id == "prospector_harness"


def test_publisher_publish():
    """Test that the publisher can publish an event."""
    p = ProspectorPublisher()
    prospect = ProspectCandidate(
        signal_ids=["signal-123"],
        trainee_id="trainee_001",
        competency_codes=["ALTITUDE_CONTROL"],
        focus_area="Altitude Maintenance",
        score=75.0,
        impact=75.0,
        confidence=0.8,
        evidence_refs=[],
        recommended_modality="DRILL",
        suggested_delivery_time=0
    )
    event_id = p.publish(prospect)
    assert isinstance(event_id, str)
    assert event_id.startswith("evt-")
    stats = p.get_stats()
    assert stats["published"] == 1


def test_harness_initialization():
    """Test that the harness initializes with default components."""
    h = ProspectorHarness()
    assert isinstance(h.fetcher, SignalEventFetcher)
    assert isinstance(h.scorer, ProspectorScorer)
    assert isinstance(h.rank_filter, ProspectorRankFilter)
    assert isinstance(h.publisher, ProspectorPublisher)


def test_harness_start_stop():
    """Test that the harness can be started and stopped."""
    h = ProspectorHarness()
    assert not h.is_running()
    h.start(duration_seconds=0.1)  # Run for a short duration
    # Give it a moment to start
    time.sleep(0.05)
    assert h.is_running()
    # Wait for it to finish
    time.sleep(0.2)
    assert not h.is_running()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])