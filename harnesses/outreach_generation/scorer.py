"""
Outreach Generation Scorer.
Converts ProspectCandidate and ResearchPack objects into OutreachDraft objects.
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Tuple

from kernel.models import (
    OutreachDraft,
    ProspectCandidate,
    ResearchPack,
    Modality,
    ClassificationLevel,
)


class OutreachScorer:
    """
    Processes prospect-research pairs to produce outreach drafts.
    """

    def __init__(self):
        # In a real implementation, this would load prompt templates, connect to LLM adapter, etc.
        # For simulation, we'll use hardcoded logic.
        pass

    def score_pair(
        self, prospect: ProspectCandidate, research: ResearchPack
    ) -> OutreachDraft:
        """
        Convert a ProspectCandidate and ResearchPack into an OutreachDraft.

        Args:
            prospect: The ProspectorCandidate.
            research: The ResearchPack.

        Returns:
            An OutreachDraft containing the generated coaching content.
        """
        # 1. Select modality (simplified version of the Modality Selector)
        modality = self._select_modality(prospect, research)

        # 2. Generate content based on modality (simulating LLM generation)
        content = self._generate_content(prospect, research, modality)

        # 3. Generate rationale (explainability)
        rationale = self._generate_rationale(prospect, research, modality)

        # 4. Confidence: combine prospect and research confidence
        confidence = min(0.95, prospect.confidence * research.confidence * 1.1)

        # 5. Evidence references: combine from prospect and research (but limit to avoid too many)
        evidence_refs = list(set(prospect.evidence_refs + research.evidence_refs))[:5]

        # 6. Suggested delivery time: use prospect's suggested delivery time or default
        suggested_delivery_time = prospect.suggested_delivery_time

        # 7. Metadata
        metadata = {
            "template_version": "v1.0",
            "model_id": "simulated-llm",
            "generation_latency_ms": random.randint(50, 200),
        }

        # Create the OutreachDraft
        draft = OutreachDraft(
            prospect_id=prospect.prospect_id,
            modality=modality,
            content=content,
            rationale=rationale,
            evidence_refs=evidence_refs,
            confidence=confidence,
            suggested_delivery_time=suggested_delivery_time,
            metadata=metadata,
        )

        return draft

    def _select_modality(
        self, prospect: ProspectCandidate, research: ResearchPack
    ) -> Modality:
        """
        Select a modality based on prospect and research characteristics.
        This is a simplified version of the logic in the LLD.
        """
        # For simulation, we'll use the prospect's recommended_modality as a base
        # and then adjust based on research confidence and classification.
        base_modality = prospect.recommended_modality

        # If research confidence is low, we might want to simplify to TEXT
        if research.confidence < 0.6:
            return Modality.TEXT

        # If the classification is SECRET or TOP_SECRET, we might avoid certain modalities that are too detailed?
        # For simplicity, we'll just return the base modality.
        return base_modality

    def _generate_content(
        self, prospect: ProspectCandidate, research: ResearchPack, modality: Modality
    ) -> Dict[str, Any]:
        """
        Generate the content for the outreach draft based on the modality.
        This simulates what the LLM would produce.

        Returns:
            A dictionary matching the OutreachDraft.content union type.
        """
        if modality == Modality.TEXT:
            # Generate a text paragraph
            text = (
                f"Hello {prospect.trainee_id}, during your recent flight you showed opportunities in {prospect.focus_area}. "
                f"Key points to consider: {research.summary} "
                f"Remember to maintain situational awareness and follow standard procedures."
            )
            return {"text": text, "drill_steps": None, "checklist_items": None}

        elif modality == Modality.DRILL:
            # Generate a list of drill steps
            drill_steps = [
                f"Step 1: Review the procedures for {prospect.focus_area}.",
                f"Step 2: Practice the corrective actions in a simulated environment.",
                f"Step 3: Execute the maneuver under instructor supervision.",
                f"Step 4: Debrief and discuss lessons learned.",
            ]
            # Truncate to a random number of steps (2-4)
            drill_steps = drill_steps[: random.randint(2, 4)]
            return {"text": None, "drill_steps": drill_steps, "checklist_items": None}

        elif modality == Modality.CHECKLIST:
            # Generate a checklist
            checklist_items = [
                {"step": "Verify altitude instruments are functioning correctly.", "reference": "AFI 11-202, Para 3.1"},
                {"step": "Cross-check altitude with GPS and ground radar.", "reference": "AFI 11-202, Para 3.2"},
                {"step": "If deviation exceeds 100ft, initiate correction procedure.", "reference": "AFI 11-202, Para 3.3"},
            ]
            # Trim to a random number of items (2-3)
            checklist_items = checklist_items[: random.randint(2, 3)]
            return {"text": None, "drill_steps": None, "checklist_items": checklist_items}

        else:  # SIM_REPLAY or default
            # For SIM_REPLAY, we might output a scenario JSON, but for simplicity we'll treat as TEXT
            text = f"Simulated replay scenario for {prospect.focus_area}: Review the attached scenario and execute the correct procedures."
            return {"text": text, "drill_steps": None, "checklist_items": None}

    def _generate_rationale(
        self, prospect: ProspectCandidate, research: ResearchPack, modality: Modality
    ) -> str:
        """
        Generate a rationale explaining why this outreach was generated.
        """
        rationale_parts = [
            f"Prospect {prospect.prospect_id} identified with score {prospect.score:.1f} in {prospect.focus_area}.",
            f"Research pack {research.pack_id} provides {len(research.doctrine_refs)} doctrine references and {len(research.historical_refs)} historical examples.",
            f"Selected modality: {modality.value} based on prospect score and research confidence.",
        ]
        return " ".join(rationale_parts)


# Example usage and simple test
if __name__ == "__main__":
    from harnesses.outreach_generation.fetcher import OutreachFetcher

    fetcher = OutreachFetcher()
    scorer = OutreachScorer()

    print("Scoring 3 prospect-research pairs:")
    for prospect, research in fetcher.fetch_batch(batch_size=3):
        draft = scorer.score_pair(prospect, research)
        print(f"Draft for prospect {prospect.prospect_id}:")
        print(f"  Modality: {draft.modality}")
        print(f"  Confidence: {draft.confidence:.2f}")
        print(f"  Rationale: {draft.rationale}")
        if draft.content.get("text"):
            print(f"  Content (text): {draft.content['text'][:100]}...")
        elif draft.content.get("drill_steps"):
            print(f"  Content (drill_steps): {draft.content['drill_steps']}")
        elif draft.content.get("checklist_items"):
            print(f"  Content (checklist_items): {draft.content['checklist_items']}")
        print()