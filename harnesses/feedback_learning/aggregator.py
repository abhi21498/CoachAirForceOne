"""
Feedback/Learning Aggregation Engine.
Aggregates rewards by dimensions and computes statistics.
"""

from __future__ import annotations

import time
from collections import defaultdict
from typing import Dict, List, Tuple, Any, Optional
import math


class AggregationWindow:
    """
    Holds a sliding window of reward values for a given dimension key.
    """

    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self.values: List[float] = []
        self.timestamps: List[float] = []

    def add(self, value: float, timestamp: float = None) -> None:
        if timestamp is None:
            timestamp = time.time()
        self.values.append(value)
        self.timestamps.append(timestamp)
        # Trim to max_size
        if len(self.values) > self.max_size:
            excess = len(self.values) - self.max_size
            self.values = self.values[excess:]
            self.timestamps = self.timestamps[excess:]

    def mean(self) -> float:
        if not self.values:
            return 0.0
        return sum(self.values) / len(self.values)

    def stdev(self) -> float:
        if len(self.values) < 2:
            return 0.0
        avg = self.mean()
        variance = sum((x - avg) ** 2 for x in self.values) / (len(self.values) - 1)
        return math.sqrt(variance)

    def count(self) -> int:
        return len(self.values)

    def recent_mean(self, seconds: float) -> float:
        """Mean of values within the last `seconds` seconds."""
        cutoff = time.time() - seconds
        recent = [v for v, t in zip(self.values, self.timestamps) if t >= cutoff]
        if not recent:
            return 0.0
        return sum(recent) / len(recent)


class Aggregator:
    """
    Aggregates rewards by multiple dimensions (focus_area, modality, etc.).
    Provides methods to evaluate triggers.
    """

    def __init__(self, window_size: int = 1000):
        self.window_size = window_size
        # Mapping from dimension tuple -> AggregationWindow
        self._windows: Dict[tuple, AggregationWindow] = defaultdict(
            lambda: AggregationWindow(max_size=window_size)
        )

    def add(
        self,
        reward: float,
        dimensions: Dict[str, Any],
        timestamp: float = None,
    ) -> None:
        """
        Add a reward observation with its dimensions.
        """
        # Create a tuple key from sorted dimension items for consistent hashing
        key = tuple(sorted(dimensions.items()))
        self._windows[key].add(reward, timestamp)

    def get_stats(self, dimensions: Dict[str, Any]) -> Dict[str, float]:
        """
        Return mean, stdev, count for the given dimensions.
        """
        key = tuple(sorted(dimensions.items()))
        window = self._windows.get(key)
        if window is None:
            return {"mean": 0.0, "stdev": 0.0, "count": 0}
        return {
            "mean": window.mean(),
            "stdev": window.stdev(),
            "count": window.count(),
        }

    def evaluate_trigger(
        self,
        dimensions: Dict[str, Any],
        threshold_mean: float = 0.5,
        threshold_stdev_factor: float = 1.0,
    ) -> bool:
        """
        Determine if a trigger should fire based on recent performance.
        Simple rule: if mean > threshold_mean and (mean - threshold_mean) > stdev * factor.
        """
        stats = self.get_stats(dimensions)
        mean = stats["mean"]
        stdev = stats["stdev"]
        if mean <= threshold_mean:
            return False
        # Require that the excess is statistically significant
        if stdev == 0:
            return mean > threshold_mean
        return (mean - threshold_mean) > (stdev * threshold_stdev_factor)

    def clear(self) -> None:
        self._windows.clear()