"""
Human Review Fetcher.
Generates simulated OutreachDraft objects for testing.
"""

from __future__ import annotations

import random
import time
from typing import Generator, Tuple, List

from kernel.models import (
    OutreachDraft,
    ProspectCandidate,
    ResearchPack,
    generate_id,
    Modality,
)

class HumanReviewFetcher:
    """
    Generates simulated OutreachDraft objects to mimic the output of the Outreach Generation Harness.
    """

    def __init__(self, draft_count: int = 10):
        """
        Initialize the fetcher with a number of drafts to generate.

        Args:
            draft_count: Number of drafts to generate in a batch.
        """
        self.draft_count = draft_count

    def fetch_drafts(self, duration_seconds: int = 10) -> Generator[OutreachDraft, None, None]:
        """
        Generate simulated outreach drafts for the given duration.
        Yields one draft every 0.1 seconds per draft (simulating a stream).

        Args:
            duration_seconds: How long to generate drafts.

        Yields:
            OutreachDraft objects.
        """
        start_time = time.time()
        end_time = start_time + duration_seconds

        while time.time() < end_time:
            for _ in range(self.draft_count):
                yield self._generate_draft()
                # Sleep a bit to simulate time between drafts
                time.sleep(0.01)
            # Sleep between batches
            time.sleep(0.1)

    def fetch_batch(self, batch_size: int = 100) -> List[OutreachDraft]:
        """
        Fetch a batch of simulated outreach drafts.

        Args:
            batch_size: Number of drafts to generate.

        Returns:
            List of OutreachDraft objects.
        """
        return [self._generate_draft() for _ in range(batch_size)]

    def _generate_draft(self) -> OutreachDraft:
        """
        Generate a single simulated OutreachDraft.

        Returns:
            An OutreachDraft object.
        """
        # Generate a mock prospect and research to include in the draft
        prospect_id = f"prospect-{generate_id()}"
        research_id = f"research-{generate_id()}"

        # Randomly choose a modality
        modality = random.choice(list(Modality))

        # Generate content based on modality
        if modality == Modality.TEXT:
            content = {
                "text": f"This is a sample text outreach for prospect {prospect_id}.",
                "drill_steps": None,
                "checklist_items": None,
            }
        elif modality == Modality.DRILL:
            content = {
                "text": None,
                "drill_steps": [
                    {"step": "Step 1: Review the procedure", "expected_outcome": "Understand the steps"},
                    {"step": "Step 2: Practice the maneuver", "expected_outcome": "Execute correctly"},
                ],
                "checklist_items": None,
            }
        elif modality == Modality.CHECKLIST:
            content = {
                "text": None,
                "drill_steps": None,
                "checklist_items": [
                    {"step": "Check instrument A", "reference": "Manual 1", "pass_fail_criteria": "Within green range"},
                    {"step": "Verify setting B", "reference": "Manual 2", "pass_fail_criteria": "Set to 5"},
                ],
            }
        else:  # SIM_REPLAY
            content = {
                "text": f"Scenario: Practice emergency procedure for {prospect_id}. Triggers: low altitude, high speed. Desired actions: pull up, reduce speed.",
                "drill_steps": None,
                "checklist_items": None,
            }

        # Generate a rationale
        rationale = f"This outreach was generated for prospect {prospect_id} focusing on {modality.value} modality based on research into skill improvement."

        # Evidence references (mock)
        evidence_refs = [f"evidence-{generate_id()}" for _ in range(random.randint(0, 3))]

        # Confidence between 0.5 and 0.9
        confidence = random.uniform(0.5, 0.9)

        # Metadata
        metadata = {
            "template_version": "v1.0",
            "model_id": "test-model",
            "generation_latency_ms": random.randint(50, 200),
        }

        # Create the OutreachDraft
        draft = OutreachDraft(
            prospect_id=prospect_id,
            modality=modality,
            content=content,
            rationale=rationale,
            evidence_refs=evidence_refs,
            confidence=confidence,
            suggested_delivery_time=random.randint(0, 300),  # 0 to 5 minutes
            metadata=metadata,
        )

        return draft


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    fetcher = HumanReviewFetcher(draft_count=5)
    print("Fetching 5 outreach drafts:")
    for draft in fetcher.fetch_drafts(duration_seconds=2):
        print(
            f"Draft: {draft.prospect_id}, Modality: {draft.modality}, "
            f"Confidence: {draft.confidence:.2f}"
        )
        print(f"  Rationale: {draft.rationale[:50]}...")
        print()