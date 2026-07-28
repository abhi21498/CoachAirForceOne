"""
LLM Generator for Outreach Generation Harness.
Simulates calling the Kernel LLM Adapter and returns a structured response.
"""

from __future__ import annotations

import json
import time
from typing import Dict, Any, Optional

from kernel.models import Modality


class LLMGenerator:
    """
    Simulates the Kernel LLM Adapter (POST /llm/chat) for outreach generation.
    In a real implementation, this would make an HTTP request to the LLM service.
    """

    def __init__(self, model_id: str = "simulated-llm"):
        """
        Initialize the LLM generator.

        Args:
            model_id: Identifier of the model to use.
        """
        self.model_id = model_id

    def generate(
        self,
        prompt: str,
        modality: Modality,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> Dict[str, Any]:
        """
        Generate a response from the LLM based on the prompt and modality.

        Args:
            prompt: The rendered prompt string.
            modality: The expected output modality.
            temperature: Sampling temperature (lower = more deterministic).
            max_tokens: Maximum tokens to generate.

        Returns:
            A dictionary containing the LLM's response, parsed according to the modality.
        """
        # Simulate network delay
        time.sleep(0.1)  # 100ms delay

        # For simulation, we'll return a canned response based on the modality
        if modality == Modality.TEXT:
            response_text = (
                "Hello Trainee, during your recent flight you showed opportunities in altitude maintenance. "
                "Key points to consider: maintain situational awareness, cross-check instruments, and follow standard procedures. "
                "Remember to maintain situational awareness and follow standard procedures."
            )
            return {
                "text": response_text,
                "drill_steps": None,
                "checklist_items": None,
                "scenario_description": None,
                "triggers": None,
                "desired_actions": None,
                "rationale": "This advice is based on standard operating procedures and historical lessons learned from similar deviations.",
            }

        elif modality == Modality.DRILL:
            response_obj = {
                "drill_steps": [
                    {
                        "step": "Review the altitude hold procedures in the flight manual.",
                        "expected_outcome": "Trainee can recall the correct procedures without hesitation.",
                    },
                    {
                        "step": "Practice altitude holds in the simulator with varying turbulence levels.",
                        "expected_outcome": "Trainee maintains altitude within ±50 feet for 2 minutes.",
                    },
                    {
                        "step": "Execute an altitude hold during a real flight under instructor supervision.",
                        "expected_outcome": "Trainee maintains altitude within ±100 feet for 5 minutes.",
                    },
                ],
                "rationale": "Progressive practice from knowledge to simulator to real flight ensures skill retention and transfer.",
            }
            return response_obj

        elif modality == Modality.CHECKLIST:
            response_obj = {
                "checklist_items": [
                    {
                        "step": "Verify altitude instruments are powered and functioning.",
                        "reference": "AFI 11-202v3 Para 3.1",
                        "pass_fail_criteria": "All altimeter flags are off and indicators move smoothly.",
                    },
                    {
                        "step": "Cross-check altitude with GPS and ground radar during level flight.",
                        "reference": "AFI 11-202v3 Para 3.2",
                        "pass_fail_criteria": "Discrepancy between instruments is less than 50 feet.",
                    },
                    {
                        "step": "If altitude deviation exceeds 100ft, initiate correction procedure.",
                        "reference": "AFI 11-202v3 Para 3.3",
                        "pass_fail_criteria": "Correction is initiated within 10 seconds and reduces deviation.",
                    },
                ],
                "rationale": "Systematic cross-checking reduces the likelihood of undetected altitude deviations.",
            }
            return response_obj

        else:  # SIM_REPLAY
            response_obj = {
                "scenario_description": "During a simulated instrument meteorological conditions (IMC) approach, the primary altimeter fails.",
                "triggers": ["Primary altimeter shows rapid deviation", "Cross-check with secondary altimeter shows disagreement"],
                "desired_actions": [
                    "Notify ATC of instrument failure",
                    "Switch to standby altimeter",
                    "Execute missed approach procedure if unable to maintain altitude",
                ],
                "rationale": "Preparing for instrument failure scenarios ensures trainees know the correct emergency procedures.",
            }
            return response_obj


# Example usage and simple test
if __name__ == "__main__":
    from harnesses.outreach_generation.prompt_renderer import PromptRenderer
    from harnesses.outreach_generation.modality_selector import ModalitySelector
    from harnesses.outreach_generation.fetcher import OutreachFetcher

    llm = LLMGenerator()
    renderer = PromptRenderer()
    fetcher = OutreachFetcher()
    selector = ModalitySelector()

    print("Testing LLM generation for 2 samples:")
    for prospect, research in fetcher.fetch_pairs(duration_seconds=2):
        primary_modality, _ = selector.select_modality(prospect, research)
        prompt = renderer.render_prompt(prospect, research, primary_modality)
        response = llm.generate(prompt, primary_modality)
        print(f"\nModality: {primary_modality.value}")
        print("LLM Response:")
        print(json.dumps(response, indent=2))
        print("-" * 80)