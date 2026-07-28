"""
Prospector Rank Filter for Prospect Identification Harness.
Ranks prospect candidates by score (or other criteria).
"""

from __future__ import annotations

from typing import List, Optional

from kernel.models import ProspectCandidate


class ProspectorRankFilter:
    """
    Ranks prospect candidates to prioritize which ones to surface first.
    """

    def __init__(self, ranking_criteria: str = "score"):
        """
        Initialize the rank filter.

        Args:
            ranking_criteria: The field to rank by. Options: "score", "impact", "confidence".
                              For simplicity, we only implement "score" here.
        """
        self.ranking_criteria = ranking_criteria

    def rank(self, prospects: List[ProspectCandidate], top_n: Optional[int] = None) -> List[ProspectCandidate]:
        """
        Rank prospects and optionally return the top N.

        Args:
            prospects: List of ProspectCandidate objects to rank.
            top_n: If provided, return only the top N prospects after ranking.
                   If None, return all prospects sorted.

        Returns:
            List of ProspectCandidate sorted by ranking criteria (descending).
        """
        if not prospects:
            return []

        # Determine the key function based on ranking criteria
        if self.ranking_criteria == "score":
            key_func = lambda p: p.score
        elif self.ranking_criteria == "impact":
            key_func = lambda p: p.impact
        elif self.ranking_criteria == "confidence":
            key_func = lambda p: p.confidence
        else:
            # Default to score
            key_func = lambda p: p.score

        # Sort descending (highest first)
        ranked = sorted(prospects, key=key_func, reverse=True)

        if top_n is not None:
            return ranked[:top_n]
        return ranked


# Example usage
if __name__ == "__main__":
    from kernel.models import ProspectCandidate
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
    rf = ProspectorRankFilter()
    ranked = rf.rank([p1, p2], top_n=1)
    print(f"Top prospect score: {ranked[0].score}")