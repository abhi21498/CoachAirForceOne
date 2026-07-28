"""
Signal Fetcher for Signal Monitoring Harness.
Responsible for fetching raw telemetry data from various sources.
"""

from __future__ import annotations

import random
import time
from typing import Dict, Any, Generator, Optional
from datetime import datetime, timedelta


class RawSignal:
    """Raw signal representation before normalization."""
    def __init__(
        self,
        timestamp: float,
        source_id: str,
        metric_name: str,
        value: float,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.timestamp = timestamp
        self.source_id = source_id
        self.metric_name = metric_name
        self.value = value
        self.metadata = metadata or {}


class SignalFetcher:
    """
    Fetches raw telemetry signals from simulated sources.
    In a real implementation, this would connect to simulators, sensors, etc.
    """

    def __init__(self, sources: Optional[list] = None):
        """
        Initialize the fetcher with a list of sources to monitor.
        Each source is a dict with: id, metric_range, base_value, anomaly_chance
        """
        if sources is None:
            # Default simulated sources
            self.sources = [
                {
                    "id": "sim_001",
                    "metric": "altitude",
                    "base": 30000,
                    "range": 1000,
                    "anomaly_chance": 0.05
                },
                {
                    "id": "sim_001",
                    "metric": "airspeed",
                    "base": 250,
                    "range": 50,
                    "anomaly_chance": 0.05
                },
                {
                    "id": "bio_001",
                    "metric": "heart_rate",
                    "base": 70,
                    "range": 20,
                    "anomaly_chance": 0.1
                }
            ]
        else:
            self.sources = sources

    def fetch_raw_signals(self, duration_seconds: int = 10) -> Generator[RawSignal, None, None]:
        """
        Generate raw signals for the given duration.
        Yields one raw signal per second per source (simplified).
        """
        start_time = time.time()
        end_time = start_time + duration_seconds

        while time.time() < end_time:
            for source in self.sources:
                # Simulate some noise
                noise = random.uniform(-1, 1) * source["range"] * 0.1
                value = source["base"] + noise

                # Occasionally inject an anomaly
                if random.random() < source["anomaly_chance"]:
                    value += random.uniform(-1, 1) * source["range"] * 2

                yield RawSignal(
                    timestamp=time.time(),
                    source_id=source["id"],
                    metric_name=source["metric"],
                    value=value,
                    metadata={"simulation": True}
                )
            # Sleep a bit to simulate real-time sampling
            time.sleep(0.1)  # 10Hz per source, but we loop through sources quickly

    def fetch_batch(self, batch_size: int = 100) -> list[RawSignal]:
        """
        Fetch a batch of raw signals.
        """
        signals = []
        for _ in range(batch_size):
            # Pick a random source
            source = random.choice(self.sources)
            noise = random.uniform(-1, 1) * source["range"] * 0.1
            value = source["base"] + noise

            if random.random() < source["anomaly_chance"]:
                value += random.uniform(-1, 1) * source["range"] * 2

            signals.append(RawSignal(
                timestamp=time.time(),
                source_id=source["id"],
                metric_name=source["metric"],
                value=value,
                metadata={"simulation": True}
            ))
        return signals