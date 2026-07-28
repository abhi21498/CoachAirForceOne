"""
Prospector Fetcher for Prospect Identification Harness.
Generates simulated SignalEvent objects for testing.
"""

from __future__ import annotations

import random
import time
from typing import Generator, Optional

from kernel.models import SignalEvent, EventType, AnomalyType, DataQuality, generate_id


class SignalEventFetcher:
    """
    Generates simulated SignalEvent objects to mimic the output of the Signal Monitoring Harness.
    """

    def __init__(self, sources: Optional[list] = None):
        """
        Initialize the fetcher with a list of sources to simulate.
        Each source is a dict with: id, metric_name, base_value, range, anomaly_chance
        """
        if sources is None:
            # Default simulated sources (same as signal monitor for consistency)
            self.sources = [
                {
                    "id": "sim_001",
                    "metric_name": "altitude",
                    "base": 30000,
                    "range": 1000,
                    "anomaly_chance": 0.05
                },
                {
                    "id": "sim_001",
                    "metric_name": "airspeed",
                    "base": 250,
                    "range": 50,
                    "anomaly_chance": 0.05
                },
                {
                    "id": "bio_001",
                    "metric_name": "heart_rate",
                    "base": 70,
                    "range": 20,
                    "anomaly_chance": 0.1
                }
            ]
        else:
            self.sources = sources

    def fetch_signal_events(self, duration_seconds: int = 10) -> Generator[SignalEvent, None, None]:
        """
        Generate simulated signal events for the given duration.
        Yields one signal event per second per source (simplified).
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
                    anomaly_type = self._infer_anomaly_type(source["metric_name"])
                    severity = random.uniform(1.0, 5.0)  # anomaly severity between 1 and 5
                    event_type = EventType.ANOMALY
                    data_quality = DataQuality.DEGRADED
                else:
                    anomaly_type = None
                    severity = 0.0
                    event_type = EventType.RAW
                    data_quality = DataQuality.NOMINAL

                yield SignalEvent(
                    event_id=generate_id(),
                    timestamp=int(time.time() * 1000),
                    source_id=source["id"],
                    event_type=event_type,
                    anomaly_type=anomaly_type,
                    severity=severity if anomaly_type else None,
                    payload={
                        "metric_name": source["metric_name"].encode('utf-8'),
                        "raw_value": str(value).encode('utf-8'),
                        "units": self._infer_units(source["metric_name"]).encode('utf-8')
                    },
                    evidence_refs=[],  # Could be populated with raw data references
                    data_quality=data_quality
                )
            # Sleep a bit to simulate real-time sampling
            time.sleep(0.1)  # 10Hz per source, but we loop through sources quickly

    def fetch_batch(self, batch_size: int = 100) -> list[SignalEvent]:
        """
        Fetch a batch of simulated signal events.
        """
        events = []
        for _ in range(batch_size):
            # Pick a random source
            source = random.choice(self.sources)
            noise = random.uniform(-1, 1) * source["range"] * 0.1
            value = source["base"] + noise

            if random.random() < source["anomaly_chance"]:
                value += random.uniform(-1, 1) * source["range"] * 2
                anomaly_type = self._infer_anomaly_type(source["metric_name"])
                severity = random.uniform(1.0, 5.0)
                event_type = EventType.ANOMALY
                data_quality = DataQuality.DEGRADED
            else:
                anomaly_type = None
                severity = 0.0
                event_type = EventType.RAW
                data_quality = DataQuality.NOMINAL

            events.append(SignalEvent(
                event_id=generate_id(),
                timestamp=int(time.time() * 1000),
                source_id=source["id"],
                event_type=event_type,
                anomaly_type=anomaly_type,
                severity=severity if anomaly_type else None,
                payload={
                    "metric_name": source["metric_name"].encode('utf-8'),
                    "raw_value": str(value).encode('utf-8'),
                    "units": self._infer_units(source["metric_name"]).encode('utf-8')
                },
                evidence_refs=[],
                data_quality=data_quality
            ))
        return events

    @staticmethod
    def _infer_anomaly_type(metric_name: str) -> Optional[AnomalyType]:
        """Infer anomaly type from metric name."""
        metric_lower = metric_name.lower()
        if "altitude" in metric_lower or "height" in metric_lower:
            return AnomalyType.DEVIATION
        elif "speed" in metric_lower or "velocity" in metric_lower or "airspeed" in metric_lower:
            return AnomalyType.EXCEEDANCE
        elif "heart" in metric_lower or "rate" in metric_lower:
            return AnomalyType.PHYSIO_STRESS
        else:
            return AnomalyType.DEVIATION  # default

    @staticmethod
    def _infer_units(metric_name: str) -> str:
        """Infer units from metric name."""
        metric_lower = metric_name.lower()
        if "altitude" in metric_lower or "height" in metric_lower:
            return "feet"
        if "speed" in metric_lower or "velocity" in metric_lower or "airspeed" in metric_lower:
            return "knots"
        if "heart" in metric_lower or "pulse" in metric_lower:
            return "bpm"
        if "temperature" in metric_lower or "temp" in metric_lower:
            return "celsius"
        if "pressure" in metric_lower:
            return "psi"
        return "units"


# Example usage and simple test
if __name__ == "__main__":
    f = SignalEventFetcher()
    for event in f.fetch_signal_events(duration_seconds=5):
        print(f"Event: {event.event_type}, Severity: {event.severity}, Metric: {event.payload[b'metric_name'].decode('utf-8')}")