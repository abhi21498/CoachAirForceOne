"""
Research Fetcher for Research Harness.
Generates simulated ProspectCandidate objects for testing.
"""

from __future__ import annotations

import random
import time
from typing import Generator, Optional

from kernel.models import (
    ProspectCandidate,
    generate_id,
    Modality,
)


class ResearchFetcher:
    """
    Generates simulated ProspectCandidate objects to mimic the output of the Prospect Identification Harness.
    """

    def __init__(self, prospect_count: int = 10):
        """
        Initialize the fetcher with a number of prospects to generate.

        Args:
            prospect_count: Number of prospects to generate in a batch.
        """
        self.prospect_count = prospect_count

    def fetch_prospects(self, duration_seconds: int = 10) -> Generator[ProspectCandidate, None, None]:
        """
        Generate simulated prospect candidates for the given duration.
        Yields one prospect every 0.1 seconds per prospect (simulating a stream).

        Args:
            duration_seconds: How long to generate prospects.

        Yields:
            ProspectCandidate objects.
        """
        start_time = time.time()
        end_time = start_time + duration_seconds

        while time.time() < end_time:
            for _ in range(self.prospect_count):
                yield self._generate_prospect()
                # Sleep a bit to simulate time between prospects
                time.sleep(0.01)
            # Sleep between batches
            time.sleep(0.1)

    def fetch_batch(self, batch_size: int = 100) -> list[ProspectCandidate]:
        """
        Fetch a batch of simulated prospect candidates.

        Args:
            batch_size: Number of prospects to generate.

        Returns:
            List of ProspectCandidate objects.
        """
        return [self._generate_prospect() for _ in range(batch_size)]

    def _generate_prospect(self) -> ProspectCandidate:
        """
        Generate a single simulated ProspectCandidate.

        Returns:
            A ProspectCandidate with random but plausible values.
        """
        # Simulate different focus areas and competency codes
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

        return prospect


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    fetcher = ResearchFetcher(prospect_count=5)
    print("Fetching 5 prospects:")
    for prospect in fetcher.fetch_prospects(duration_seconds=2):
        print(
            f"Prospect: {prospect.prospect_id}, Focus: {prospect.focus_area}, "
            f"Score: {prospect.score:.1f}, Modality: {prospect.recommended_modality}"
        )