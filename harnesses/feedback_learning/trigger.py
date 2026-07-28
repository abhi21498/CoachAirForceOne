"""
Feedback/Learning Trigger Evaluator.
Determines when to trigger model/prompt updates based on aggregated metrics.
"""

from __future__ import annotations

from enum import Enum
from typing import Dict, Any, Optional, Tuple
import time


class UpdateType(str, Enum):
    NONE = "NONE"
    PROMPT_VERSION = "PROMPT_VERSION"
    MODEL_FINETUNE = "MODEL_FINETUNE"
    PROMPT_AB_TEST = "PROMPT_AB_TEST"


class TriggerEvaluator:
    """
    Evaluates various triggers and returns the appropriate action.
    """

    def __init__(
        self,
        reward_threshold: float = 0.5,
        reward_stdev_factor: float = 1.0,
        prompt_drift_threshold: float = -0.5,  # mean reward < -0.5 sigma
        model_drift_threshold: float = 0.1,  # cosine similarity drop > 0.1
        safety_regression_threshold: float = -1.0,  # safety delta < -1.0
    ):
        self.reward_threshold = reward_threshold
        self.reward_stdev_factor = reward_stdev_factor
        self.prompt_drift_threshold = prompt_drift_threshold
        self.model_drift_threshold = model_drift_threshold
        self.safety_regression_threshold = safety_regression_threshold

    def evaluate(
        self,
        aggregator: "Aggregator",  # forward reference
        dimensions: Dict[str, Any],
        recent_safety_delta: Optional[float] = None,
        recent_prompt_reward_mean: Optional[float] = None,
        recent_prompt_reward_stdev: Optional[float] = None,
        model_embedding_drift: Optional[float] = None,
    ) -> Tuple[UpdateType, Dict[str, Any]]:
        """
        Determine which update to trigger, if any.
        Returns (UpdateType, update_details).
        """
        # 1. Safety regression check (highest priority)
        if (
            recent_safety_delta is not None
            and recent_safety_delta < self.safety_regression_threshold
        ):
            return (
                UpdateType.PROMPT_VERSION,
                {
                    "target_harness": "outreach_generation",
                    "action": "rollback_to_last_safe",
                    "new_version": "rollback",
                    "confidence": 0.9,
                    "reason": f"Safety regression detected: delta {recent_safety_delta}",
                },
            )

        # 2. Prompt drift: mean reward significantly below baseline
        if (
            recent_prompt_reward_mean is not None
            and recent_prompt_reward_stdev is not None
            and recent_prompt_reward_mean < self.prompt_drift_threshold * recent_prompt_reward_stdev
        ):
            return (
                UpdateType.PROMPT_VERSION,
                {
                    "target_harness": "outreach_generation",
                    "action": "increment_minor_version",
                    "new_version": "bump",
                    "confidence": 0.8,
                    "reason": f"Prompt drift: mean reward {recent_prompt_reward_mean:.3f} < {self.prompt_drift_threshold}*std",
                },
            )

        # 3. Model drift: embedding drift exceeds threshold
        if (
            model_embedding_drift is not None
            and model_embedding_drift > self.model_drift_threshold
        ):
            return (
                UpdateType.MODEL_FINETUNE,
                {
                    "target_harness": "outreach_generation",
                    "action": "queue_finetune_job",
                    "new_version": "new_model",
                    "confidence": 0.85,
                    "reason": f"Embedding drift {model_embedding_drift:.3f} > {self.model_drift_threshold}",
                },
            )

        # 4. Reward-based trigger: aggregated reward exceeds threshold
        if aggregator.evaluate_trigger(
            dimensions,
            threshold_mean=self.reward_threshold,
            threshold_stdev_factor=self.reward_stdev_factor,
        ):
            # Determine if we should do A/B test or direct promotion
            # For simplicity, we'll choose A/B test if we have enough samples
            stats = aggregator.get_stats(dimensions)
            if stats["count"] >= 30:
                return (
                    UpdateType.PROMPT_AB_TEST,
                    {
                        "target_harness": "outreach_generation",
                        "action": "start_ab_test",
                        "new_version": "candidate_v2",
                        "confidence": 0.75,
                        "reason": f"Reward trigger: mean {stats['mean']:.3f} > {self.reward_threshold}",
                    },
                )
            else:
                return (
                    UpdateType.PROMPT_VERSION,
                    {
                        "target_harness": "outreach_generation",
                        "action": "increment_minor_version",
                        "new_version": "bump",
                        "confidence": 0.7,
                        "reason": f"Reward trigger but low sample count ({stats['count']})",
                    },
                )

        # 5. No trigger
        return (UpdateType.NONE, {})