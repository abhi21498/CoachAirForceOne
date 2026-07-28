"""
Research Rank Filter for Research Harness.
Ranks research packs by confidence (or other criteria).
"""

from __future__ import annotations

from typing import List, Optional

from kernel.models import ResearchPack


class ResearchRankFilter:
    """
    Ranks research packs to prioritize which ones to surface first.
    """

    def __init__(self, ranking_criteria: str = "confidence"):
        """
        Initialize the rank filter.

        Args:
            ranking_criteria: The field to rank by. Options: "confidence", "score".
                              For simplicity, we only implement "confidence" here.
        """
        self.ranking_criteria = ranking_criteria

    def rank(self, research_packs: List[ResearchPack], top_n: Optional[int] = None) -> List[ResearchPack]:
        """
        Rank research packs and optionally return the top N.

        Args:
            research_packs: List of ResearchPack objects to rank.
            top_n: If provided, return only the top N packs after ranking.
                   If None, return all packs sorted.

        Returns:
            List of ResearchPack sorted by ranking criteria (descending).
        """
        if not research_packs:
            return []

        # Determine the key function based on ranking criteria
        if self.ranking_criteria == "confidence":
            key_func = lambda p: p.confidence
        elif self.ranking_criteria == "score":
            # Note: ResearchPack does not have a 'score' field; we might use prospect's score?
            # But ResearchPack has no score. We'll use confidence as fallback.
            key_func = lambda p: p.confidence
        else:
            # Default to confidence
            key_func = lambda p: p.confidence

        # Sort descending (highest first)
        ranked = sorted(research_packs, key=key_func, reverse=True)

        if top_n is not None:
            return ranked[:top_n]
        return ranked


# Example usage and simple test
if __name__ == "__main__":
    from harnesses.research.fetcher import ResearchFetcher
    from harnesses.research.processor import ResearchProcessor

    fetcher = ResearchFetcher()
    processor = ResearchProcessor()
    ranker = ResearchRankFilter()

    print("Ranking 5 research packs by confidence:")
    packs = []
    for prospect in fetcher.fetch_prospects(duration_seconds=2):
        pack = processor.process_prospect(prospect)
        packs.append(pack)

    ranked_packs = ranker.rank(packs, top_n=3)
    for i, pack in enumerate(ranked_packs):
        print(f"{i+1}. Pack: {pack.pack_id}, Confidence: {pack.confidence:.2f}")