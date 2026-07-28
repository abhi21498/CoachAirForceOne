"""
Research Processor for Research Harness.
Converts ProspectCandidate objects into ResearchPack objects.
"""

from __future__ import annotations

import random
from typing import Any, Dict, List

from kernel.models import (
    ProspectCandidate,
    ResearchPack,
    generate_id,
    ClassificationLevel,
)


class ResearchProcessor:
    """
    Processes prospect candidates to produce research packs.
    """

    def __init__(self):
        # In a real implementation, this would initialize connections to vector DBs, LLM adapter, etc.
        pass

    def process_prospect(self, prospect: ProspectCandidate) -> ResearchPack:
        """
        Convert a ProspectCandidate into a ResearchPack.

        Args:
            prospect: The ProspectorCandidate to process.

        Returns:
            A ResearchPack containing synthesized research.
        """
        # Simulate processing delay
        # In reality, this would involve:
        #   1. Querying vector databases for doctrine and historical data
        #   2. Enforcing classification
        #   3. Summarizing with LLM
        #   4. Validating faithfulness
        #   5. Assembling the pack

        # For simulation, we'll generate plausible dummy data.

        # Generate a pack ID
        pack_id = f"pack-{generate_id()}"

        # Generate some mock doctrine references
        doctrine_refs = []
        for i in range(random.randint(1, 3)):
            doctrine_refs.append(
                {
                    "doc_id": f"doc-{generate_id()[:8]}",
                    "section": random.choice(["Introduction", "Procedures", "Emergency"]),
                    "classification": random.choice(["UNCLASSIFIED", "SECRET"]),
                    "relevance_score": round(random.uniform(0.5, 1.0), 2),
                }
            )

        # Generate some mock historical references
        historical_refs = []
        for i in range(random.randint(1, 3)):
            historical_refs.append(
                {
                    "sortie_id": f"sortie-{generate_id()[:8]}",
                    "similarity": round(random.uniform(0.6, 0.95), 2),
                    "outcome": random.choice(["SUCCESS", "PARTIAL_SUCCESS", "FAILURE"]),
                    "lessons_learned": f"Lesson learned from sortie {i+1}.",
                    "classification": random.choice(["UNCLASSIFIED", "SECRET"]),
                }
            )

        # Generate a mock summary
        summary = (
            f"Research on {prospect.focus_area} for {prospect.trainee_id}. "
            f"Key points: maintain situational awareness, follow procedures, and monitor for anomalies. "
            f"Based on {len(doctrine_refs)} doctrine sources and {len(historical_refs)} historical sorties."
        )

        # Confidence: combine prospect confidence with some randomness
        confidence = min(0.95, prospect.confidence * random.uniform(0.9, 1.1))

        # Classification: take the highest from doctrine and historical refs, or default to UNCLASSIFIED
        classifications = [ref.get("classification", "UNCLASSIFIED") for ref in doctrine_refs + historical_refs]
        # Map to order: UNCLASSIFIED < SECRET < TOP_SECRET
        order = {"UNCLASSIFIED": 0, "SECRET": 1, "TOP_SECRET": 2}
        max_class = max(classifications, key=lambda c: order.get(c, 0))
        classification = ClassificationLevel[max_class]  # Convert to enum

        # Evidence refs: combine prospect's evidence refs with some generated ones
        evidence_refs = list(prospect.evidence_refs)
        evidence_refs.extend([f"evidence-{generate_id()}" for _ in range(random.randint(0, 2))])

        # Create the ResearchPack
        research_pack = ResearchPack(
            pack_id=pack_id,
            prospect_id=prospect.prospect_id,
            doctrine_refs=doctrine_refs,
            historical_refs=historical_refs,
            summary=summary,
            confidence=confidence,
            classification=classification,
            evidence_refs=evidence_refs,
        )

        return research_pack


# Example usage and simple test
if __name__ == "__main__":
    from harnesses.research.fetcher import ResearchFetcher

    fetcher = ResearchFetcher()
    processor = ResearchProcessor()

    print("Processing 3 prospects:")
    for prospect in fetcher.fetch_prospects(duration_seconds=2):
        pack = processor.process_prospect(prospect)
        print(
            f"Pack: {pack.pack_id}, Prospect: {pack.prospect_id}, "
            f"Confidence: {pack.confidence:.2f}, Classification: {pack.classification.name}"
        )
        print(f"  Summary: {pack.summary[:100]}...")