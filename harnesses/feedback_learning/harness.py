"""
Feedback/Learning Harness.
Orchestrates collector, reward, aggregator, trigger evaluator, and publisher
to close the learning loop.
"""

from __future__ import annotations

import threading
import time
from typing import Optional

from .collector import FeedbackCollector
from .reward import RewardCalculator
from .aggregator import Aggregator
from .publisher import LearningEventPublisher
from kernel.models import UpdateType


class FeedbackLearningHarness:
    """
    Main harness for the Feedback/Learning loop.
    """

    def __init__(
        self,
        batch_size: int = 10,
        eval_interval_seconds: float = 5.0,
        reward_threshold: float = 0.3,
    ):
        self.collector = FeedbackCollector(batch_size=batch_size)
        self.reward_calculator = RewardCalculator()
        self.aggregator = Aggregator()
        self.publisher = LearningEventPublisher()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.eval_interval = eval_interval_seconds
        self.reward_threshold = reward_threshold
        self._last_eval = time.time()

    def start(self, duration_seconds: Optional[float] = None) -> None:
        """
        Start the harness loop.
        If duration_seconds is provided, run for that duration then stop.
        """
        if self._thread and self._thread.is_alive():
            raise RuntimeError("Harness already running")
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, args=(duration_seconds,), daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Signal the harness to stop."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5.0)

    def is_alive(self) -> bool:
        """Return True if the harness thread is currently running."""
        return self._thread is not None and self._thread.is_alive()

    def _run_loop(self, duration_seconds: Optional[float]) -> None:
        start_time = time.time()
        while not self._stop_event.is_set():
            # Check duration limit
            if duration_seconds and (time.time() - start_time) >= duration_seconds:
                break

            # Fetch a batch of thread.closed + outcome
            batch = self.collector.fetch_batch()
            for thread_closed, outcome in batch:
                # Compute reward
                reward, components = self.reward_calculator.compute_reward(thread_closed, outcome)

                # Determine dimensions for aggregation (simplified)
                dimensions = {
                    "focus_area": getattr(thread_closed, "focus_area", "general"),
                    "modality": getattr(thread_closed, "modality", "general"),
                    "trainee_id": thread_closed.trainee_id,
                }

                # Add to aggregator
                self.aggregator.add(reward, dimensions, timestamp=time.time())

            # Periodic evaluation
            now = time.time()
            if now - self._last_eval >= self.eval_interval:
                self._evaluate_triggers()
                self._last_eval = now

            # Avoid busy loop
            time.sleep(0.5)

        # Final evaluation before stopping
        self._evaluate_triggers()

    def _evaluate_triggers(self) -> None:
        """
        Evaluate triggers for each dimension combination and publish learning events
        if thresholds are met.
        """
        # Iterate over all dimension keys tracked by the aggregator
        for dim_key, window in self.aggregator._windows.items():
            # Reconstruct dimensions dict from the key (tuple of (k, v) pairs)
            if not dim_key:
                # Skip empty key (should not happen with our usage)
                continue
            dimensions = dict(dim_key)
            stats = self.aggregator.get_stats(dimensions)
            mean_reward = stats["mean"]
            count = stats["count"]
            stdev = stats["stdev"]

            if count >= 5:
                # Simple trigger: if average reward exceeds threshold, trigger a prompt version bump
                if mean_reward > self.reward_threshold:
                    # Build update details
                    update_details = {
                        "target_harness": "outreach_generation",
                        "action": "prompt_version_increment",
                        "new_version": "v2.0",  # placeholder
                        "confidence": 0.8,
                    }
                    # Use the first dimension set for the event (could be more sophisticated)
                    focus_area = dimensions.get("focus_area", "general")
                    prospect_id = dimensions.get("prospect_id", "unknown")
                    thread_id = f"thread-{dimensions.get('trainee_id', 'unknown')}-{int(time.time())}"
                    self.publisher.publish(
                        thread_id=thread_id,
                        prospect_id=prospect_id,
                        focus_area=focus_area,
                        reward=mean_reward,
                        reward_components={},  # aggregated components not stored
                        triggered_update=UpdateType.PROMPT_VERSION,
                        update_details=update_details,
                        confidence=0.9,
                    )
                    # After triggering, we could reset the window for this dimension to avoid repeated triggers
                    # For simplicity, we clear the window for this dimension
                    self.aggregator._windows[dim_key].values.clear()
                    self.aggregator._windows[dim_key].timestamps.clear()
                    # Break after first trigger to avoid multiple publishes in one eval cycle
                    break
                # Optional: add other trigger conditions (model drift, safety regression, etc.)
                # For brevity, we omit them in this basic implementation.
        # If no triggers fired, we could still publish a NONE event to keep the flow,
        # but we skip for now to reduce noise.