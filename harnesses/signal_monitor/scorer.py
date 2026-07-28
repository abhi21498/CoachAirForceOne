"""
Signal Scorer for Signal Monitoring Harness.
Responsible for scoring signal events based on severity and context.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from kernel.models import SignalEvent


class SignalScorer:
    """
    Scores signal events to determine priority and urgency.
    """

    def __init__(self, weights: Optional[dict] = None):
        """
        Initialize the scorer with optional weights for different factors.

        Default weights:
        - severity: 0.5
        - data_quality: 0.2 (penalty for poor quality)
        - source_criticality: 0.3 (based on source ID)
        """
        self.weights = weights or {
            "severity": 0.5,
            "data_quality": 0.2,
            "source_criticality": 0.3
        }

    def score_event(self, event: SignalEvent) -> SignalEvent:
        """
        Score the event and update its payload with a score.

        Args:
            event: The SignalEvent from the filter.

        Returns:
            The same event with added score components in payload (as bytes).
        """
        # Base score from severity (0-5 scale, convert to 0-100)
        severity_score = 0.0
        if event.severity is not None:
            # severity is 0-5, map to 0-100 linearly
            severity_score = min(event.severity * 20, 100)  # 5*20=100

        # Data quality penalty
        quality_penalty = 0.0
        if event.data_quality:
            # NOMINAL=0, DEGRADED=0.2, INTERPOLATED=0.4, MISSING=0.6 (example)
            quality_map = {
                "NOMINAL": 0.0,
                "DEGRADED": 0.2,
                "INTERPOLATED": 0.4,
                "MISSING": 0.6
            }
            quality_penalty = quality_map.get(event.data_quality.value, 0.5) * 20  # up to 12 points penalty

        # Source criticality (simplified: simulate critical sources)
        source_criticality = 0.0
        critical_sources = ["sim_001", "bio_001", "flight_001"]  # example
        if event.source_id in critical_sources:
            source_criticality = 20  # full points for critical source
        else:
            source_criticality = 10  # partial

        # Compute weighted score
        raw_score = (
            severity_score * self.weights["severity"] +
            (100 - quality_penalty) * self.weights["data_quality"] +  # invert penalty to reward
            source_criticality * self.weights["source_criticality"]
        )

        # Normalize to 0-100 (ensure it's within bounds)
        final_score = max(0, min(100, raw_score))

        # Update payload: we need to store bytes values
        if event.payload is None:
            event.payload = {}
        # Store score as a string encoded to bytes
        event.payload["score"] = str(final_score).encode('utf-8')
        # Store each component as a separate field
        event.payload["score_components_severity"] = str(round(severity_score, 2)).encode('utf-8')
        event.payload["score_components_quality"] = str(round(quality_penalty, 2)).encode('utf-8')
        event.payload["score_components_source"] = str(round(source_criticality, 2)).encode('utf-8')

        return event


# Example usage
if __name__ == "__main__":
    # This is just for demonstration
    from harnesses.signal_monitor.fetcher import RawSignal, SignalFetcher
    from harnesses.signal_monitor.filter import SignalFilter

    f = SignalFetcher()
    filt = SignalFilter()
    scorer = SignalScorer()

    for raw in f.fetch_raw_signals(duration_seconds=2):
        event = filt.filter_raw_signal(raw)
        if event:
            scored_event = scorer.score_event(event)
            # Decode the payload for display
            score_str = scored_event.payload.get("score", b"0").decode('utf-8')
            sev_str = scored_event.payload.get("score_components_severity", b"0").decode('utf-8')
            qual_str = scored_event.payload.get("score_components_quality", b"0").decode('utf-8')
            src_str = scored_event.payload.get("score_components_source", b"0").decode('utf-8')
            print(f"Event: {event.event_type}, Score: {score_str}, "
                  f"Severity: {sev_str}, Quality: {qual_str}, Source: {src_str}")