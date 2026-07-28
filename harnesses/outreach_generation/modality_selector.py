"""
Modality Selector for Outreach Generation Harness.
Selects the appropriate coaching modality based on various factors.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from kernel.models import ProspectCandidate, ResearchPack, Modality


class ModalitySelector:
    """
    Selects the outreach modality (TEXT, DRILL, CHECKLIST, SIM_REPLAY) based on
    prospect data, research data, and hypothetical trainee/IP preferences.
    """

    def __init__(self):
        # Weights for different factors (should sum to 1.0)
        self.weights = {
            "ip_preference": 0.4,
            "anomaly_type": 0.3,
            "severity": 0.2,
            "trainee_phase": 0.1,
        }

    def select_modality(
        self,
        prospect: ProspectCandidate,
        research: ResearchPack,
        # In a real implementation, we would fetch trainee/IP profiles from kernel services
        # For now, we'll simulate them
        trainee_profile: Dict = None,
        ip_preferences: Dict = None,
    ) -> Tuple[Modality, List[Modality]]:
        """
        Select the primary modality and provide a fallback chain.

        Args:
            prospect: The ProspectorCandidate.
            research: The ResearchPack.
            trainee_profile: Dict containing trainee info (e.g., training_phase).
            ip_preferences: Dict containing instructor preferences.

        Returns:
            Tuple of (primary_modality, fallback_chain).
        """
        # Default values if not provided
        if trainee_profile is None:
            trainee_profile = {"training_phase": "INITIAL"}  # or "CONTINUATION"
        if ip_preferences is None:
            ip_preferences = {"modality_ranking": ["TEXT", "DRILL", "CHECKLIST", "SIM_REPLAY"]}

        # Score each modality based on the factors
        scores = {modality: 0.0 for modality in Modality}

        # Factor 1: IP Preference (0.4 weight)
        # Invert the ranking so that first choice gets highest score
        modality_ranking = ip_preferences.get("modality_ranking", [])
        for i, modality in enumerate(modality_ranking):
            # Reverse order: first choice gets score 4, last gets 1 (if 4 items)
            score = len(modality_ranking) - i
            scores[modality] += score * self.weights["ip_preference"]

        # Factor 2: Anomaly Type (0.3 weight)
        # We don't have anomaly type in prospect/research, so we'll infer from focus area or competency codes
        # For simplicity, we'll map focus area to anomaly type propensity
        anomaly_prone = {
            "Altitude Maintenance": "DEVIATION",
            "Airspeed Control": "EXCEEDANCE",
            "Physiological Stress Management": "PHYSIO_STRESS",
            "Navigation": "DEVIATION",
            "Communication": "DEVIATION",
        }
        # We don't have a direct anomaly type, so we'll skip this factor for now and assign a default
        # In a real system, we would have anomaly type from the signal event
        # For now, we'll assign a neutral score
        for modality in Modality:
            scores[modality] += 0.5 * self.weights["anomaly_type"]  # neutral

        # Factor 3: Severity (0.2 weight)
        # We can use the prospect score as a proxy for severity (higher score = more severe issue?)
        # But note: in the prospect, a high score means a high-priority prospect (more coaching needed)
        # Let's assume that higher prospect score means higher severity
        severity_score = prospect.score / 100.0  # Normalize to 0-1
        # Map severity to modality preference: higher severity -> more interactive (DRILL/SIM_REPLAY)
        severity_modality_map = {
            (0.0, 0.3): [Modality.TEXT, Modality.CHECKLIST],
            (0.3, 0.7): [Modality.DRILL, Modality.TEXT],
            (0.7, 1.0): [Modality.SIM_REPLAY, Modality.DRILL],
        }
        for (low, high), preferred_modalities in severity_modality_map.items():
            if low <= severity_score < high:
                for modality in preferred_modalities:
                    scores[modality] += 1.0 * self.weights["severity"]
                break

        # Factor 4: Trainee Phase (0.1 weight)
        # Initial learners might benefit more from DRILL/CHECKLIST, experienced from TEXT
        trainee_phase = trainee_profile.get("training_phase", "INITIAL")
        if trainee_phase == "INITIAL":
            phase_modality_pref = [Modality.DRILL, Modality.CHECKLIST, Modality.TEXT]
        else:  # CONTINUATION
            phase_modality_pref = [Modality.TEXT, Modality.DRILL, Modality.CHECKLIST]
        for i, modality in enumerate(phase_modality_pref):
            # Give higher score to preferred modalities
            score = len(phase_modality_pref) - i
            scores[modality] += score * self.weights["trainee_phase"]

        # Normalize scores (optional, but we can just pick the max)
        # Find the modality with the highest score
        primary_modality = max(scores, key=scores.get)

        # Create a fallback chain: start with primary, then others in descending score order
        sorted_modalities = sorted(modals := list(Modality), key=lambda m: scores[m], reverse=True)
        # Remove duplicates while preserving order
        seen = set()
        fallback_chain = []
        for m in sorted_modalities:
            if m not in seen:
                fallback_chain.append(m)
                seen.add(m)

        return primary_modality, fallback_chain


# Example usage and simple test
if __name__ == "__main__":
    from harnesses.outreach_generation.fetcher import OutreachFetcher

    selector = ModalitySelector()
    fetcher = OutreachFetcher()

    print("Testing modality selection on 3 samples:")
    for prospect, research in fetcher.fetch_pairs(duration_seconds=2):
        primary, fallbacks = selector.select_modality(prospect, research)
        print(
            f"Prospect {prospect.prospect_id} (score: {prospect.score:.1f}, focus: {prospect.focus_area}) -> "
            f"Primary: {primary.value}, Fallbacks: {[m.value for m in fallbacks]}"
        )