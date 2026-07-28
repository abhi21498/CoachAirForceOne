"""
Conversation Management Fetcher.
Simulates fetching approved ReviewDecision and OutreachDraft from the event bus.
"""

from __future__ import annotations

import random
import time
from typing import Generator, Tuple, Optional

from kernel.models import (
    ReviewDecision,
    OutreachDraft,
    Modality,
    ReviewAction,
    ReviewRole,
    generate_id,
    now_ms,
)

class ConversationFetcher:
    """
    Simulates a NATS consumer for coach.cmh.decisions (filtered for APPROVE).
    For testing, we generate synthetic ReviewDecision and OutreachDraft pairs.
    """

    def __init__(self, decision_count: int = 10):
        """
        Initialize the fetcher.

        Args:
            decision_count: Number of synthetic decisions to generate.
        """
        self.decision_count = decision_count
        self._index = 0
        # Pre-generate a pool of decisions and drafts
        self._pool: list[tuple[ReviewDecision, OutreachDraft]] = self._generate_pool()

    def _generate_pool(self) -> list[tuple[ReviewDecision, OutreachDraft]]:
        pool = []
        for i in range(self.decision_count):
            # Generate a prospect ID
            prospect_id = f"prospect-{generate_id()[:8]}"
            # Generate a draft ID
            draft_id = f"draft-{generate_id()[:8]}"
            # Generate a reviewer ID
            reviewer_id = f"reviewer-{generate_id()[:8]}"
            # Randomly choose an action (but we only want APPROVE for the fetcher)
            # In reality, the consumer would filter for APPROVE only.
            # We'll generate APPROVE decisions.
            action = ReviewAction.APPROVE
            # Create a simple outreach draft
            draft = OutreachDraft(
                draft_id=draft_id,
                prospect_id=prospect_id,
                modality=random.choice(list(Modality)),
                content=self._generate_content(Modality.TEXT),  # default to TEXT for simplicity
                rationale=f"Rationale for draft {draft_id}",
                evidence_refs=[f"ref-{j}" for j in range(2)],
                confidence=random.uniform(0.7, 0.95),
                suggested_delivery_time=now_ms() + 300000,  # 5 minutes from now
                metadata={},
            )
            # Create a review decision that approves this draft
            decision = ReviewDecision(
                decision_id=f"decision-{generate_id()[:8]}",
                draft_id=draft_id,
                reviewer_id=reviewer_id,
                role=ReviewRole.INSTRUCTOR,
                action=action,
                modified_content=None,  # APPROVE means no modification
                rationale=f"Approved draft {draft_id} for prospect {prospect_id}",
                timestamp=now_ms(),
                audit_hash="",  # Will be filled by publisher if needed, but not used here
            )
            pool.append((decision, draft))
        return pool

    def _generate_content(self, modality: Modality) -> dict:
        """Generate sample content based on modality."""
        if modality == Modality.TEXT:
            return {"text": "This is a sample coaching feedback text."}
        elif modality == Modality.DRILL:
            return {
                "drill_steps": [
                    {"step": "Perform the maneuver", "expected_outcome": "Within tolerance"},
                    {"step": "Recover to straight and level", "expected_outcome": "Wings level"},
                ]
            }
        elif modality == Modality.CHECKLIST:
            return {
                "checklist_items": [
                    {"step": "Check fuel", "reference": "FM 1-1", "pass_fail_criteria": "Fuel > 20%"},
                    {"step": "Verify controls", "reference": "FM 1-2", "pass_fail_criteria": "Free and correct"},
                ]
            }
        else:  # SIM_REPLAY
            return {
                "text": "Simulate engine failure after takeoff.",
                "scenario_id": f"scenario-{generate_id()[:8]}",
            }

    def fetch_decision_draft_pair(self) -> Optional[tuple[ReviewDecision, OutreachDraft]]:
        """
        Fetch a single (decision, draft) pair.

        Returns:
            A tuple of (ReviewDecision, OutreachDraft) or None if no more.
        """
        if self._index >= len(self._pool):
            return None
        pair = self._pool[self._index]
        self._index += 1
        return pair

    def fetch_batch(self, batch_size: int = 5) -> list[tuple[ReviewDecision, OutreachDraft]]:
        """
        Fetch a batch of decision-draft pairs.

        Args:
            batch_size: Number of pairs to fetch.

        Returns:
            List of (ReviewDecision, OutreachDraft) tuples.
        """
        batch = []
        for _ in range(batch_size):
            pair = self.fetch_decision_draft_pair()
            if pair is None:
                break
            batch.append(pair)
        return batch

    def reset(self):
        """Reset the fetcher to the beginning of the pool."""
        self._index = 0


# Example usage and simple test
if __name__ == "__main__":
    f = ConversationFetcher(decision_count=5)
    print(f"Fetching {f.decision_count} decision-draft pairs...")
    for i, (decision, draft) in enumerate(f.fetch_batch(batch_size=10)):
        print(f"\nPair {i+1}:")
        print(f"  Decision ID: {decision.decision_id}, Action: {decision.action}")
        print(f"  Draft ID: {draft.draft_id}, Modality: {draft.modality.value}")
        print(f"  Prospect ID: {draft.prospect_id}")