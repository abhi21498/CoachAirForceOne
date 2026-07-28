"""
Tests for the Research Harness.
"""

import time
from unittest.mock import Mock, patch

import pytest

from harnesses.research.fetcher import ResearchFetcher
from harnesses.research.processor import ResearchProcessor
from harnesses.research.rank_filter import ResearchRankFilter
from harnesses.research.publisher import ResearchPublisher
from harnesses.research.harness import ResearchHarness
from kernel.models import ProspectCandidate, ResearchPack, generate_id, ClassificationLevel


def test_fetcher_initialization():
    """Test that the fetcher initializes with default prospect count."""
    f = ResearchFetcher()
    assert f.prospect_count == 10  # default


def test_fetcher_fetch_batch():
    """Test that the fetcher returns a batch of prospect candidates."""
    f = ResearchFetcher()
    batch = f.fetch_batch(batch_size=5)
    assert len(batch) == 5
    for prospect in batch:
        assert isinstance(prospect, ProspectCandidate)
        assert hasattr(prospect, 'prospect_id')
        assert hasattr(prospect, 'signal_ids')
        assert hasattr(prospect, 'trainee_id')
        assert hasattr(prospect, 'competency_codes')
        assert hasattr(prospect, 'focus_area')
        assert hasattr(prospect, 'score')
        assert hasattr(prospect, 'impact')
        assert hasattr(prospect, 'confidence')
        assert hasattr(prospect, 'evidence_refs')
        assert hasattr(prospect, 'recommended_modality')
        assert hasattr(prospect, 'suggested_delivery_time')


def test_processor_initialization():
    """Test that the processor initializes."""
    p = ResearchProcessor()
    assert isinstance(p, ResearchProcessor)


def test_processor_process_prospect():
    """Test that the processor converts a ProspectCandidate to a ResearchPack."""
    p = ResearchProcessor()
    # Create a sample prospect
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
    pack = p.process_prospect(prospect)
    assert isinstance(pack, ResearchPack)
    assert pack.prospect_id == prospect.prospect_id
    # Check that we have some doctrine and historical refs
    assert len(pack.doctrine_refs) >= 1
    assert len(pack.historical_refs) >= 1
    # Check that confidence is set
    assert 0.0 <= pack.confidence <= 1.0
    # Check that classification is set
    assert pack.classification in [ClassificationLevel.UNCLASSIFIED, ClassificationLevel.SECRET, ClassificationLevel.TOP_SECRET]


def test_rank_filter_initialization():
    """Test that the rank filter initializes."""
    rf = ResearchRankFilter()
    assert rf.ranking_criteria == "confidence"


def test_rank_filter_rank():
    """Test that the rank filter sorts research packs by confidence descending."""
    rf = ResearchRankFilter()
    # Create two research packs with different confidences
    pack1 = ResearchPack(
        pack_id="pack-1",
        prospect_id="prospect-1",
        doctrine_refs=[],
        historical_refs=[],
        summary="Test",
        confidence=0.9,
        classification=ClassificationLevel.UNCLASSIFIED,
        evidence_refs=[]
    )
    pack2 = ResearchPack(
        pack_id="pack-2",
        prospect_id="prospect-2",
        doctrine_refs=[],
        historical_refs=[],
        summary="Test",
        confidence=0.7,
        classification=ClassificationLevel.UNCLASSIFIED,
        evidence_refs=[]
    )
    ranked = rf.rank([pack1, pack2], top_n=1)
    assert len(ranked) == 1
    assert ranked[0].confidence == 0.9  # higher confidence first


def test_publisher_initialization():
    """Test that the publisher initializes with an event bus."""
    p = ResearchPublisher()
    assert p.event_bus is not None
    assert p.publisher_id == "research_harness"


def test_publisher_publish():
    """Test that the publisher can publish a research pack."""
    p = ResearchPublisher()
    pack = ResearchPack(
        pack_id=f"pack-{generate_id()}",
        prospect_id=f"prospect-{generate_id()}",
        doctrine_refs=[],
        historical_refs=[],
        summary="Test",
        confidence=0.8,
        classification=ClassificationLevel.UNCLASSIFIED,
        evidence_refs=[]
    )
    event_id = p.publish(pack)
    assert isinstance(event_id, str)
    assert event_id.startswith("evt-")
    stats = p.get_stats()
    assert stats["published"] == 1


def test_harness_initialization():
    """Test that the harness initializes with default components."""
    h = ResearchHarness()
    assert isinstance(h.fetcher, ResearchFetcher)
    assert isinstance(h.processor, ResearchProcessor)
    assert isinstance(h.rank_filter, ResearchRankFilter)
    assert isinstance(h.publisher, ResearchPublisher)


def test_harness_start_stop():
    """Test that the harness can be started and stopped."""
    h = ResearchHarness()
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