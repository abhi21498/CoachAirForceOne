"""
Prompt Renderer for Outreach Generation Harness.
Renders prompts for the LLM based on modality and context.
"""

from __future__ import annotations

from typing import Dict, List, Any

from jinja2 import Template

from kernel.models import ProspectCandidate, ResearchPack, Modality


class PromptRenderer:
    """
    Renders prompt templates for outreach generation.
    """

    def __init__(self):
        # Define simple templates for each modality
        # In a real system, these would be loaded from Jinja2 files in a ConfigMap
        self.templates = {
            Modality.TEXT: """
            You are an expert Air Force instructor creating a personalized coaching text for a trainee.
            Trainee ID: {{ trainee_id }}
            Focus Area: {{ focus_area }}
            Competency Codes: {{ competency_codes }}
            Research Summary: {{ research_summary }}
            Doctrine References: {{ doctrine_refs }}
            Historical References: {{ historical_refs }}
            Instructions: Provide clear, actionable advice to help the trainee improve in the focus area.
            Include specific examples from the doctrine and historical references.
            Explain why this advice is relevant (rationale).
            Keep the tone professional and supportive.
            """,
            Modality.DRILL: """
            You are an expert Air Force instructor creating a drill for a trainee to practice a specific skill.
            Trainee ID: {{ trainee_id }}
            Focus Area: {{ focus_area }}
            Competency Codes: {{ competency_codes }}
            Research Summary: {{ research_summary }}
            Doctrine References: {{ doctrine_refs }}
            Historical References: {{ historical_refs }}
            Instructions: Design a step-by-step drill that the trainee can perform to improve in the focus area.
            Each step should be clear, actionable, and based on the doctrine and historical lessons.
            Include the expected outcome for each step.
            Explain the rationale behind the drill design.
            Format your response as a JSON object with the following structure:
            {{
                "drill_steps": [
                    {{
                        "step": "Description of the step",
                        "expected_outcome": "What the trainee should achieve after this step"
                    }}
                ],
                "rationale": "Explanation of why this drill is effective"
            }}
            """,
            Modality.CHECKLIST: """
            You are an expert Air Force instructor creating a checklist for a trainee to self-assess their performance in a specific area.
            Trainee ID: {{ trainee_id }}
            Focus Area: {{ focus_area }}
            Competency Codes: {{ competency_codes }}
            Research Summary: {{ research_summary }}
            Doctrine References: {{ doctrine_refs }}
            Historical References: {{ historical_refs }}
            Instructions: Create a checklist of items the trainee should verify before, during, and after performing the task related to the focus area.
            Each checklist item should reference a specific doctrine or historical lesson.
            Include pass/fail criteria for each item.
            Explain the rationale behind the checklist.
            Format your response as a JSON object with the following structure:
            {{
                "checklist_items": [
                    {{
                        "step": "Action or condition to check",
                        "reference": "Doctrine or historical reference (e.g., 'AFI 11-202v3 Para 3.4.2')",
                        "pass_fail_criteria": "Criteria for determining pass or fail"
                    }}
                ],
                "rationale": "Explanation of why this checklist is important"
            }}
            """,
            Modality.SIM_REPLAY: """
            You are an expert Air Force instructor creating a simulator replay scenario for a trainee to practice and learn from past mistakes.
            Trainee ID: {{ trainee_id }}
            Focus Area: {{ focus_area }}
            Competency Codes: {{ competency_codes }}
            Research Summary: {{ research_summary }}
            Doctrine References: {{ doctrine_refs }}
            Historical References: {{ historical_refs }}
            Instructions: Design a simulator scenario that recreates a situation where the trainee can practice the skills related to the focus area.
            The scenario should include a brief description, the triggers, and the desired actions.
            Base the scenario on the historical references and doctrine provided.
            Explain the rationale for choosing this scenario.
            Format your response as a JSON object with the following structure:
            {{
                "scenario_description": "Brief description of the scenario",
                "triggers": ["List of events that initiate the scenario"],
                "desired_actions": ["List of actions the trainee should take"],
                "rationale": "Explanation of why this scenario is effective for learning"
            }}
            """,
        }

    def render_prompt(
        self,
        prospect: ProspectCandidate,
        research: ResearchPack,
        modality: Modality,
        # Additional context that would come from trainee/IP profiles
        trainee_name: str = "Trainee",
        rank: str = " Lt",
        platform: str = "F-16",
        training_phase: str = "INITIAL",
        ip_preferences: Dict[str, Any] = None,
    ) -> str:
        """
        Render a prompt template for the given modality and context.

        Args:
            prospect: The ProspectorCandidate.
            research: The ResearchPack.
            modality: The Modality to render for.
            trainee_name: Name of the trainee.
            rank: Rank of the trainee.
            platform: Aircraft/platform the trainee flies.
            training_phase: Training phase of the trainee.
            ip_preferences: Instructor preferences (e.g., tone, length).

        Returns:
            The rendered prompt string.
        """
        if ip_preferences is None:
            ip_preferences = {"tone": "professional", "length": "medium"}

        # Prepare the context for the template
        context = {
            "trainee_id": prospect.trainee_id,
            "trainee_name": trainee_name,
            "rank": rank,
            "platform": platform,
            "training_phase": training_phase,
            "focus_area": prospect.focus_area,
            "competency_codes": ", ".join(prospect.competency_codes),
            "research_summary": research.summary,
            "doctrine_refs": [
                f"{ref['doc_id']} Section {ref['section']} ({ref['classification']})"
                for ref in research.doctrine_refs
            ],
            "historical_refs": [
                f"Sortie {ref['sortie_id']}: {ref['outcome']} - {ref['lessons_learned']}"
                for ref in research.historical_refs
            ],
        }

        # Get the template for the modality
        template_str = self.templates.get(modality)
        if template_str is None:
            # Fallback to TEXT template
            template_str = self.templates[Modality.TEXT]

        # Render the template
        template = Template(template_str)
        return template.render(**context)


# Example usage and simple test
if __name__ == "__main__":
    from harnesses.outreach_generation.fetcher import OutreachFetcher
    from harnesses.outreach_generation.modality_selector import ModalitySelector

    renderer = Renderer()
    fetcher = OutreachFetcher()
    selector = ModalitySelector()

    print("Testing prompt rendering for 2 samples:")
    for prospect, research in fetcher.fetch_pairs(duration_seconds=2):
        primary_modality, _ = selector.select_modality(prospect, research)
        prompt = renderer.render_prompt(prospect, research, primary_modality)
        print(f"\nModality: {primary_modality.value}")
        print("Prompt:")
        print(prompt)
        print("-" * 80)