"""
Outreach Generation Fetcher.
Generates simulated ResearchPack and ProspectCandidate objects for testing.
"""

from __future__ import annotations

import random
import time
from typing import Generator, Tuple, List

from kernel.models import (
    ProspectCandidate,
    ResearchPack,
    generate_id,
    Modality,
    ClassificationLevel,
)


class OutreachFetcher:
    """
    Generates simulated ResearchPack and ProspectCandidate objects to mimic the output of the Research Harness and Prospect Identification Harness.
    """

    def __init__(self, pair_count: int = 10):
        """
        Initialize the fetcher with a number of prospect-research pairs to generate.

        Args:
            pair_count: Number of pairs to generate in a batch.
        """
        self.pair_count = pair_count

    def fetch_pairs(self, duration_seconds: int = 10) -> Generator[Tuple[ProspectCandidate, ResearchPack], None, None]:
        """
        Generate simulated prospect-research pairs for the given duration.
        Yields one pair every 0.1 seconds per pair (simulating a stream).

        Args:
            duration_seconds: How long to generate pairs.

        Yields:
            Tuples of (ProspectCandidate, ResearchPack).
        """
        start_time = time.time()
        end_time = start_time + duration_seconds

        while time.time() < end_time:
            for _ in range(self.pair_count):
                yield self._generate_pair()
                # Sleep a bit to simulate time between pairs
                time.sleep(0.01)
            # Sleep between batches
            time.sleep(0.1)

    def fetch_batch(self, batch_size: int = 100) -> List[Tuple[ProspectCandidate, ResearchPack]]:
        """
        Fetch a batch of simulated prospect-research pairs.

        Args:
            batch_size: Number of pairs to generate.

        Returns:
            List of (ProspectCandidate, ResearchPack) tuples.
        """
        return [self._generate_pair() for _ in range(batch_size)]

    def _generate_pair(self) -> Tuple[ProspectCandidate, ResearchPack]:
        """
        Generate a single simulated ProspectCandidate and ResearchPack pair.

        Returns:
            A tuple containing a ProspectCandidate and a ResearchPack.
        """
        # --- Generate ProspectCandidate ---
        focus_areas = [
            "Altitude Maintenance",
            "Airspeed Control",
            "Physiological Stress Management",
            "Navigation",
            "Communication",
        ]
        competency_map = {
            "Altitude Maintenance": ["ALTITUDE_CONTROL"],
            "Airspeed Control": ["AIRSPEED_MANAGEMENT"],
            "Physiological Stress Management": ["PHYSIOLOGICAL_MANAGEMENT"],
            "Navigation": ["NAVIGATION"],
            "Communication": ["COMMUNICATION"],
        }

        focus_area = random.choice(focus_areas)
        competency_codes = competency_map[focus_area]

        # Score between 0 and 100
        score = random.uniform(0, 100)
        impact = score * random.uniform(0.8, 1.2)  # Impact slightly different from score
        confidence = random.uniform(0.5, 0.9)  # Confidence between 0.5 and 0.9

        # Randomly choose a modality based on score
        if score > 70:
            recommended_modality = Modality.DRILL
        elif score > 40:
            recommended_modality = Modality.CHECKLIST
        else:
            recommended_modality = Modality.TEXT

        prospect = ProspectCandidate(
            signal_ids=[f"signal-{generate_id()}" for _ in range(random.randint(1, 3))],
            trainee_id=f"trainee_{random.randint(1, 100):03d}",
            competency_codes=competency_codes,
            focus_area=focus_area,
            score=score,
            impact=min(100, impact),  # Cap at 100
            confidence=confidence,
            evidence_refs=[f"evidence-{generate_id()}" for _ in range(random.randint(0, 2))],
            recommended_modality=recommended_modality,
            suggested_delivery_time=random.randint(0, 300),  # 0 to 5 minutes
        )

        # --- Generate ResearchPack ---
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
        research_confidence = min(0.95, prospect.confidence * random.uniform(0.9, 1.1))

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
        research = ResearchPack(
            pack_id=f"pack-{generate_id()}",
            prospect_id=prospect.prospect_id,
            doctrine_refs=doctrine_refs,
            historical_refs=historical_refs,
            summary=summary,
            confidence=research_confidence,
            classification=classification,
            evidence_refs=evidence_refs,
        )

        return prospect, research


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    fetcher = OutreachFetcher(pair_count=5)
    print("Fetching 5 prospect-research pairs:")
    for prospect, research in fetcher.fetch_pairs(duration_seconds=2):
        print(
            f"Prospect: {prospect.prospect_id}, Focus: {prospect.focus_area}, Score: {prospect.score:.1f}, Modality: {prospect.recommended_modality}"
        )
        print(
            f"Research: {research.pack_id}, Confidence: {research.confidence:.2f}, Classification: {research.classification.name}"
        )
        print(f"  Summary: {research.summary[:100]}...")
        print()