"""
Outreach Generation Rank Filter.
Ranks outreach drafts by confidence (or other criteria).
"""

from __future__ import annotations

from typing import List, Optional

from kernel.models import OutreachDraft


class OutreachRankFilter:
    """
    Ranks outreach drafts to prioritize which ones to surface first.
    """

    def __init__(self, ranking_criteria: str = "confidence"):
        """
        Initialize the rank filter.

        Args:
            ranking_criteria: The field to rank by. Options: "confidence", "prospect_score".
                              For simplicity, we only implement "confidence" here.
        """
        self.ranking_criteria = ranking_criteria

    def rank(self, outreach_drafts: List[OutreachDraft], top_n: Optional[int] = None) -> List[OutreachDraft]:
        """
        Rank outreach drafts and optionally return the top N.

        Args:
            outreach_drafts: List of OutreachDraft objects to rank.
            top_n: If provided, return only the top N drafts after ranking.
                   If None, return all drafts sorted.

        Returns:
            List of OutreachDraft sorted by ranking criteria (descending).
        """
        if not outreach_drafts:
            return []

        # Determine the key function based on ranking criteria
        if self.ranking_criteria == "confidence":
            key_func = lambda d: d.confidence
        elif self.ranking_criteria == "prospect_score":
            # OutreachDraft does not have prospect_score; we would need to look it up.
            # For simplicity, we'll use confidence as a fallback.
            key_func = lambda d: d.confidence
        else:
            # Default to confidence
            key_func = lambda d: d.confidence

        # Sort descending (highest first)
        ranked = sorted(outreach_drafts, key=key_func, reverse=True)

        if top_n is not None:
            return ranked[:top_n]
        return ranked


# Example usage and simple test
if __name__ == "__main__":
    from kernel.models import OutreachDraft
    import random

    ranker = OutreachRankFilter()

    # Create some drafts with different confidences
    drafts = []
    for i in range(5):
        draft = OutreachDraft(
            prospect_id=f"prospect-{i}",
            modality="TEXT",
            content={"text": f"Draft {i}", "drill_steps": None, "checklist_items": None},
            rationale=f"Rationale {i}",
            evidence_refs=[],
            confidence=random.uniform(0.5, 0.9),
            suggested_delivery_time=0,
            metadata={},
        )
        drafts.append(draft)

    print("Ranking 5 outreach drafts by confidence:")
    ranked_drafts = ranker.rank(drafts, top_n=3)
    for i, draft in enumerate(ranked_drafts):
        print(f"{i+1}. Prospect: {draft.prospect_id}, Confidence: {draft.confidence:.2f}")