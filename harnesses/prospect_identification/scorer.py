"""
Prospector Scorer for Prospect Identification Harness.
Converts SignalEvent objects into ProspectCandidate objects.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from kernel.models import (
    SignalEvent,
    ProspectCandidate,
    EventType,
    AnomalyType,
    DataQuality,
    Modality,
    ClassificationLevel,
)


class ProspectorScorer:
    """
    Scores signal events to produce prospect candidates.
    """

    def __init__(self):
        # Mapping from metric name to competency code and focus area
        self.metric_to_competency = {
            "altitude": ("ALTITUDE_CONTROL", "Altitude Maintenance"),
            "airspeed": ("AIRSPEED_MANAGEMENT", "Airspeed Control"),
            "heart_rate": ("PHYSIOLOGICAL_MANAGEMENT", "Physiological Stress Management"),
            # Default fallback
        }
        self.default_competency = ("GENERAL_PERFORMANCE", "General Performance")

    def score_event(self, event: SignalEvent) -> ProspectCandidate:
        """
        Convert a SignalEvent into a ProspectCandidate.

        Args:
            event: The SignalEvent from the signal monitor.

        Returns:
            A ProspectCandidate representing a coaching opportunity.
        """
        # Determine competency and focus area based on metric name
        # Payload keys are strings, values are bytes
        metric_name = event.payload["metric_name"].decode('utf-8')
        competency_code, focus_area = self.metric_to_competency.get(
            metric_name, self.default_competency
        )

        # Compute score based on severity (0-5) mapped to 0-100
        severity = event.severity if event.severity is not None else 0.0
        score = min(severity * 20, 100)  # 5 * 20 = 100

        # Impact: we can use the same as score for simplicity, or adjust based on other factors
        impact = score  # for now

        # Confidence based on data quality
        confidence_map = {
            DataQuality.NOMINAL: 0.9,
            DataQuality.DEGRADED: 0.6,
            DataQuality.INTERPOLATED: 0.7,
            DataQuality.MISSING: 0.3
        }
        confidence = confidence_map.get(event.data_quality, 0.5)

        # Determine recommended modality based on focus area and score
        # For simplicity: if score > 70, suggest DRILL; else if score > 40, suggest CHECKLIST; else TEXT
        if score > 70:
            recommended_modality = Modality.DRILL
        elif score > 40:
            recommended_modality = Modality.CHECKLIST
        else:
            recommended_modality = Modality.TEXT

        # Suggested delivery time: immediate (0 seconds) for high severity, else delay
        # We'll set to 0 for now (immediate)
        suggested_delivery_time = 0

        # Create the prospect candidate
        prospect = ProspectCandidate(
            signal_ids=[event.event_id],  # originating signal(s)
            trainee_id="trainee_001",  # placeholder; in reality, we would map source_id to trainee
            competency_codes=[competency_code],
            focus_area=focus_area,
            score=score,
            impact=impact,
            confidence=confidence,
            evidence_refs=event.evidence_refs,  # pass through any evidence refs
            recommended_modality=recommended_modality,
            suggested_delivery_time=suggested_delivery_time
        )

        return prospect


# Example usage
if __name__ == "__main__":
    # This is just for demonstration; normally you'd get events from the fetcher
    from harnesses.prospect_identification.fetcher import SignalEventFetcher
    f = SignalEventFetcher()
    scorer = ProspectorScorer()

    for event in f.fetch_signal_events(duration_seconds=2):
        prospect = scorer.score_event(event)
        print(f"Event: {event.event_type} -> Prospect: score={prospect.score}, focus={prospect.focus_area}")