"""
Feedback/Learning Reward Calculator.
Computes reward signal from outcome data and predicted scores.
"""

from __future__ import annotations

import random
from typing import Dict, Any, Tuple

from kernel.models import ThreadClosedEvent


class RewardCalculator:
    """
    Calculates reward = Σ(weight_i * delta_i)
    where delta_i = actual_i - expected_i (or negative for penalties).
    """

    def __init__(self):
        # Weights from LLD
        self.weights = {
            "sortie_score": 0.4,
            "safety": 0.3,
            "instructor_rating": 0.2,
            "self_assessment": 0.1,
        }
        # Cache for predicted scores per prospect (in reality would come from ProspectCandidate.score)
        self._predicted_scores: Dict[str, float] = {}

    def _get_predicted_score(self, prospect_id: str) -> float:
        """
        Retrieve or generate a predicted score for the prospect.
        In production, this would come from ProspectCandidate.score (calibrated).
        """
        if prospect_id not in self._predicted_scores:
            # Simulate a predicted score between 50 and 90
            self._predicted_scores[prospect_id] = random.uniform(50, 90)
        return self._predicted_scores[prospect_id]

    def compute_reward(
        self, thread_closed: ThreadClosedEvent, outcome: Dict[str, Any]
    ) -> Tuple[float, Dict[str, float]]:
        """
        Compute reward and return (reward, components).
        Components:
          sortie_score_delta = actual_score - predicted_score
          safety_delta = -safety_events (negative because more safety events is bad)
          instructor_rating_delta = actual_rating - expected_rating (expected = 3.0)
          self_assessment_delta = actual_self - predicted_confidence (predicted = 3.0)
        """
        prospect_id = thread_closed.prospect_id
        predicted_score = self._get_predicted_score(prospect_id)

        actual_score = outcome.get("sortie_score", 0.0)
        safety_events = outcome.get("safety_events", 0)
        instructor_rating = outcome.get("instructor_rating", 0.0)
        self_assessment = outcome.get("self_assessment", 0.0)

        # Deltas
        sortie_delta = actual_score - predicted_score
        safety_delta = -float(safety_events)  # negative penalty
        instructor_delta = instructor_rating - 3.0  # expecting average 3
        self_delta = self_assessment - 3.0  # expecting average 3

        # Weighted sum
        reward = (
            self.weights["sortie_score"] * sortie_delta
            + self.weights["safety"] * safety_delta
            + self.weights["instructor_rating"] * instructor_delta
            + self.weights["self_assessment"] * self_delta
        )

        components = {
            "sortie_score_delta": sortie_delta,
            "safety_delta": safety_delta,
            "instructor_rating_delta": instructor_delta,
            "self_assessment_delta": self_delta,
        }
        return reward, components