"""
Tests for the Outreach Generation Harness.
"""

import time
from unittest.mock import Mock, patch

import pytest

from harnesses.outreach_generation.fetcher import OutreachFetcher
from harnesses.outreach_generation.modality_selector import ModalitySelector
from harnesses.outreach_generation.prompt_renderer import PromptRenderer
from harnesses.outreach_generation.llm_generator import LLMGenerator
from harnesses.outreach_generation.post_processor import OutreachPostProcessor
from harnesses.outreach_generation.publisher import OutreachPublisher
from harnesses.outreach_generation.harness import OutreachHarness
from kernel.models import (
    ProspectCandidate,
    ResearchPack,
    OutreachDraft,
    Modality,
    ClassificationLevel,
    generate_id,
)


def test_fetcher_initialization():
    """Test that the fetcher initializes with default pair count."""
    f = OutreachFetcher()
    assert f.pair_count == 10  # default


def test_fetcher_fetch_batch():
    """Test that the fetcher returns a batch of prospect-research pairs."""
    f = OutreachFetcher()
    batch = f.fetch_batch(batch_size=5)
    assert len(batch) == 5
    for prospect, research in batch:
        assert isinstance(prospect, ProspectCandidate)
        assert isinstance(research, ResearchPack)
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
        assert hasattr(research, 'pack_id')
        assert hasattr(research, 'prospect_id')
        assert hasattr(research, 'doctrine_refs')
        assert hasattr(research, 'historical_refs')
        assert hasattr(research, 'summary')
        assert hasattr(research, 'confidence')
        assert hasattr(research, 'classification')
        assert hasattr(research, 'evidence_refs')


def test_modality_selector_initialization():
    """Test that the modality selector initializes."""
    s = ModalitySelector()
    assert isinstance(s, ModalitySelector)


def test_modality_selector_select_modality():
    """Test that the modality selector returns a modality and fallback chain."""
    s = ModalitySelector()
    # Create a dummy prospect and research
    prospect = ProspectCandidate(
        prospect_id="prospect-123",
        signal_ids=["signal-1"],
        trainee_id="trainee_001",
        competency_codes=["ALTITUDE_CONTROL"],
        focus_area="Altitude Maintenance",
        score=75.0,
        impact=75.0,
        confidence=0.8,
        evidence_refs=[],
        recommended_modality=Modality.DRILL,
        suggested_delivery_time=0
    )
    research = ResearchPack(
        pack_id="pack-123",
        prospect_id="prospect-123",
        doctrine_refs=[],
        historical_refs=[],
        summary="Test research",
        confidence=0.8,
        classification=ClassificationLevel.UNCLASSIFIED,
        evidence_refs=[]
    )
    primary, fallbacks = s.select_modality(prospect, research)
    assert isinstance(primary, Modality)
    assert isinstance(fallbacks, list)
    assert len(fallbacks) > 0
    assert primary in fallbacks  # primary should be in the fallback chain


def test_prompt_renderer_render_prompt():
    """Test that the prompt renderer produces a non-empty string."""
    r = PromptRenderer()
    prospect = ProspectCandidate(
        prospect_id="prospect-123",
        signal_ids=["signal-1"],
        trainee_id="trainee_001",
        competency_codes=["ALTITUDE_CONTROL"],
        focus_area="Altitude Maintenance",
        score=75.0,
        impact=75.0,
        confidence=0.8,
        evidence_refs=[],
        recommended_modality=Modality.DRILL,
        suggested_delivery_time=0
    )
    research = ResearchPack(
        pack_id="pack-123",
        prospect_id="prospect-123",
        doctrine_refs=[],
        historical_refs=[],
        summary="Test research",
        confidence=0.8,
        classification=ClassificationLevel.UNCLASSIFIED,
        evidence_refs=[]
    )
    prompt = r.render_prompt(prospect, research, Modality.TEXT)
    assert isinstance(prompt, str)
    assert len(prompt) > 0
    # Check that the trainee ID is in the prompt
    assert prospect.trainee_id in prompt
    # Also check that the focus area is in the prompt
    assert prospect.focus_area in prompt


def test_llm_generator_initialization():
    """Test that the LLM generator initializes."""
    l = LLMGenerator()
    assert isinstance(l, LLMGenerator)


def test_llm_generator_generate():
    """Test that the LLM generator returns a dictionary."""
    l = LLMGenerator()
    result = l.generate("Test prompt", Modality.TEXT)
    assert isinstance(result, dict)
    # Check that it has the expected keys for TEXT modality
    assert "text" in result
    assert "rationale" in result


def test_post_processor_initialization():
    """Test that the post-processor initializes."""
    p = OutreachPostProcessor()
    assert isinstance(p, OutreachPostProcessor)


def test_post_processor_process():
    """Test that the post-processor returns an OutreachDraft."""
    p = OutreachPostProcessor()
    # Create a mock LLM output
    raw_output = {
        "text": "This is a test outreach message.",
        "rationale": "This is the rationale.",
        "drill_steps": None,
        "checklist_items": None,
    }
    prospect = ProspectCandidate(
        prospect_id="prospect-123",
        signal_ids=["signal-1"],
        trainee_id="trainee_001",
        competency_codes=["ALTITUDE_CONTROL"],
        focus_area="Altitude Maintenance",
        score=75.0,
        impact=75.0,
        confidence=0.8,
        evidence_refs=[],
        recommended_modality=Modality.DRILL,
        suggested_delivery_time=0
    )
    research = ResearchPack(
        pack_id="pack-123",
        prospect_id="prospect-123",
        doctrine_refs=[],
        historical_refs=[],
        summary="Test research",
        confidence=0.8,
        classification=ClassificationLevel.UNCLASSIFIED,
        evidence_refs=[]
    )
    # Pass the modality to the process method
    draft = p.process(raw_output, prospect, research, Modality.TEXT)
    assert isinstance(draft, OutreachDraft)
    assert draft.prospect_id == prospect.prospect_id
    assert draft.modality == Modality.TEXT
    assert draft.content["text"] == "This is a test outreach message."
    assert draft.rationale == "This is the rationale."


def test_publisher_initialization():
    """Test that the publisher initializes with an event bus."""
    p = OutreachPublisher()
    assert p.event_bus is not None
    assert p.publisher_id == "outreach_harness"


def test_publisher_publish():
    """Test that the publisher can publish an outreach draft."""
    p = OutreachPublisher()
    draft = OutreachDraft(
        prospect_id=f"prospect-{generate_id()}",
        modality="TEXT",
        content={"text": "Test outreach", "drill_steps": None, "checklist_items": None},
        rationale="Test rationale",
        evidence_refs=[],
        confidence=0.8,
        suggested_delivery_time=0,
        metadata={},
    )
    event_id = p.publish(draft)
    assert isinstance(event_id, str)
    assert event_id.startswith("evt-")
    stats = p.get_stats()
    assert stats["published"] == 1


def test_harness_initialization():
    """Test that the harness initializes with default components."""
    h = OutreachHarness()
    assert isinstance(h.fetcher, OutreachFetcher)
    assert isinstance(h.modality_selector, ModalitySelector)
    assert isinstance(h.prompt_renderer, PromptRenderer)
    assert isinstance(h.llm_generator, LLMGenerator)
    assert isinstance(h.post_processor, OutreachPostProcessor)
    assert isinstance(h.publisher, OutreachPublisher)


def test_harness_start_stop():
    """Test that the harness can be started and stopped."""
    h = OutreachHarness()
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