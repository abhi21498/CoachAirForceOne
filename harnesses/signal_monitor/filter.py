"""
Signal Filter for Signal Monitoring Harness.
Responsible for normalizing raw signals and detecting anomalies.
"""

from __future__ import annotations

import statistics
from typing import List, Dict, Any, Optional
from collections import deque

from kernel.models import SignalEvent, EventType, AnomalyType, DataQuality
from kernel.models import generate_id, now_ms


class SignalFilter:
    """
    Filters and normalizes raw signals, detecting anomalies.
    Uses simple statistical methods for anomaly detection.
    """

    def __init__(self, window_size: int = 50, anomaly_threshold: float = 2.5):
        """
        Initialize the filter.

        Args:
            window_size: Number of recent samples to use for baseline calculation.
            anomaly_threshold: Number of standard deviations beyond which a point is considered anomalous.
        """
        self.window_size = window_size
        self.anomaly_threshold = anomaly_threshold
        # Store recent values per metric per source for baseline calculation
        self._history: dict[str, dict[str, deque]] = {}  # source_id -> metric_name -> deque of values

    def _get_history(self, source_id: str, metric_name: str) -> deque:
        """Get or create the history deque for a source-metric pair."""
        if source_id not in self._history:
            self._history[source_id] = {}
        if metric_name not in self._history[source_id]:
            self._history[source_id][metric_name] = deque(maxlen=self.window_size)
        return self._history[source_id][metric_name]

    def filter_raw_signal(self, raw_signal) -> Optional[SignalEvent]:
        """
        Process a raw signal and return a SignalEvent if it's valid.

        Args:
            raw_signal: RawSignal object from fetcher.

        Returns:
            SignalEvent or None if the signal is invalid.
        """
        # Basic validation
        if raw_signal.value is None or not isinstance(raw_signal.value, (int, float)):
            return None

        # Update history
        history = self._get_history(raw_signal.source_id, raw_signal.metric_name)
        history.append(raw_signal.value)

        # Need enough history to compute statistics
        if len(history) < 5:
            # Not enough data yet, treat as nominal
            anomaly_type = None
            severity = 0.0
            data_quality = DataQuality.NOMINAL
        else:
            # Compute mean and standard deviation of the history
            hist_list = list(history)
            mean = statistics.mean(hist_list)
            stdev = statistics.stdev(hist_list) if len(hist_list) > 1 else 0.0

            # Avoid division by zero
            if stdev == 0:
                stdev = 0.001

            # Calculate z-score
            z_score = abs((raw_signal.value - mean) / stdev)

            # Determine anomaly type and severity
            if z_score > self.anomaly_threshold:
                anomaly_detected = True
                severity = min(z_score / self.anomaly_threshold, 5.0)  # Cap at 5.0 for severity scaling
                # Determine anomaly type based on metric (simplified)
                if "altitude" in raw_signal.metric_name.lower():
                    anomaly_type = AnomalyType.DEVIATION
                elif "speed" in raw_signal.metric_name.lower() or "airspeed" in raw_signal.metric_name.lower():
                    anomaly_type = AnomalyType.EXCEEDANCE
                elif "heart" in raw_signal.metric_name.lower() or "rate" in raw_signal.metric_name.lower():
                    anomaly_type = AnomalyType.PHYSIO_STRESS
                else:
                    anomaly_type = AnomalyType.DEVIATION  # default
                data_quality = DataQuality.DEGRADED
            else:
                anomaly_detected = False
                anomaly_type = None
                severity = 0.0
                data_quality = DataQuality.NOMINAL

        # Create SignalEvent
        event = SignalEvent(
            event_id=generate_id(),
            timestamp=int(raw_signal.timestamp * 1000),  # convert to milliseconds
            source_id=raw_signal.source_id,
            event_type=EventType.ANOMALY if anomaly_type else EventType.RAW,
            anomaly_type=anomaly_type,
            severity=severity if anomaly_type else None,
            payload={
                "metric_name": raw_signal.metric_name.encode('utf-8'),
                "raw_value": str(raw_signal.value).encode('utf-8'),
                "units": self._infer_units(raw_signal.metric_name).encode('utf-8')
            },
            evidence_refs=[],  # Could be populated with raw data references
            data_quality=data_quality
        )

        return event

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
    # This is just for demonstration; not part of the harness
    f = SignalFetcher()
    filt = SignalFilter()
    for raw in f.fetch_raw_signals(duration_seconds=5):
        event = filt.filter_raw_signal(raw)
        if event and event.event_type == "ANOMALY":
            print(f"Anomaly detected: {event}")