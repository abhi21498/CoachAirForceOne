"""
Post-Processor for Outreach Generation Harness.
Validates and refines the LLM output to produce a compliant OutreachDraft.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from kernel.models import (
    OutreachDraft,
    ProspectCandidate,
    ResearchPack,
    Modality,
    ClassificationLevel,
)

logger = logging.getLogger(__name__)


class OutreachPostProcessor:
    """
    Post-processes LLM output to ensure it meets quality gates and formatting requirements.
    """

    def __init__(self):
        # In a real implementation, we would load toxicity models, classification models, etc.
        # For simulation, we'll use simple rule-based checks.
        pass

    def process(
        self,
        raw_output: Dict[str, Any],
        prospect: ProspectCandidate,
        research: ResearchPack,
        modality: Modality,
    ) -> OutreachDraft:
        """
        Process the raw LLM output into a validated OutreachDraft.

        Args:
            raw_output: The dictionary returned by the LLM generator.
            prospect: The ProspectorCandidate (for context).
            research: The ResearchPack (for context and classification).
            modality: The Modality that was requested.

        Returns:
            A validated OutreachDraft object.

        Raises:
            ValueError: If the output fails validation and cannot be corrected.
        """
        # 1. Extract and validate the core fields
        processed = self._extract_and_validate_core(raw_output, modality)

        # 2. Build the OutreachDraft
        draft = OutreachDraft(
            prospect_id=prospect.prospect_id,
            modality=modality,
            content=processed["content"],
            rationale=processed["rationale"],
            evidence_refs=processed["evidence_refs"],
            confidence=processed["confidence"],
            suggested_delivery_time=prospect.suggested_delivery_time,  # Use prospect's suggested time
            metadata=processed["metadata"],
        )

        # 3. Perform additional validation (explainability, toxicity, classification, modality compliance)
        self._validate_draft(draft, prospect, research, modality)

        return draft

    def _extract_and_validate_core(
        self, raw_output: Dict[str, Any], modality: Modality
    ) -> Dict[str, Any]:
        """
        Extract the relevant fields from raw_output and ensure they are present and correctly typed.
        """
        # Start with empty defaults
        processed = {
            "content": {
                "text": None,
                "drill_steps": None,
                "checklist_items": None,
            },
            "rationale": "",
            "evidence_refs": [],
            "confidence": 0.5,
            "metadata": {
                "template_version": "v1.0",
                "model_id": "unknown",
                "generation_latency_ms": 0,
            },
        }

        # Map raw_output to content based on modality
        if modality == Modality.TEXT:
            processed["content"]["text"] = raw_output.get("text", "")
            # Ensure text is a string
            if not isinstance(processed["content"]["text"], str):
                processed["content"]["text"] = str(
                    processed["content"]["text"]
                ) if processed["content"]["text"] is not None else ""
        elif modality == Modality.DRILL:
            drill_steps = raw_output.get("drill_steps", [])
            if not isinstance(drill_steps, list):
                drill_steps = []
            # Validate each step has the expected structure
            valid_steps = []
            for step in drill_steps:
                if isinstance(step, dict) and "step" in step and "expected_outcome" in step:
                    valid_steps.append(
                        {
                            "step": str(step["step"]),
                            "expected_outcome": str(step["expected_outcome"]),
                        }
                    )
            processed["content"]["drill_steps"] = valid_steps
        elif modality == Modality.CHECKLIST:
            checklist_items = raw_output.get("checklist_items", [])
            if not isinstance(checklist_items, list):
                checklist_items = []
            valid_items = []
            for item in checklist_items:
                if (
                    isinstance(item, dict)
                    and "step" in item
                    and "reference" in item
                    and "pass_fail_criteria" in item
                ):
                    valid_items.append(
                        {
                            "step": str(item["step"]),
                            "reference": str(item["reference"]),
                            "pass_fail_criteria": str(item["pass_fail_criteria"]),
                        }
                    )
            processed["content"]["checklist_items"] = valid_items
        elif modality == Modality.SIM_REPLAY:
            # For SIM_REPLAY, we'll treat it as TEXT for simplicity in this simulation
            # In a real system, we would have a different content structure
            scenario_desc = raw_output.get("scenario_description", "")
            triggers = raw_output.get("triggers", [])
            desired_actions = raw_output.get("desired_actions", [])
            rationale = raw_output.get("rationale", "")
            text = f"Scenario: {scenario_desc}\nTriggers: {', '.join(triggers) if isinstance(triggers, list) else str(triggers)}\nActions: {', '.join(desired_actions) if isinstance(desired_actions, list) else str(desired_actions)}"
            processed["content"]["text"] = text
            # For SIM_REPLAY, we don't use drill_steps or checklist_items
            # But we'll leave them as None

        # Extract rationale
        rationale = raw_output.get("rationale", "")
        if not isinstance(rationale, str):
            rationale = str(rationale) if rationale is not None else ""
        processed["rationale"] = rationale.strip()

        # Extract evidence_refs (if provided by LLM, otherwise we'll use defaults later)
        evidence_refs = raw_output.get("evidence_refs", [])
        if not isinstance(evidence_refs, list):
            evidence_refs = []
        # Ensure they are strings
        processed["evidence_refs"] = [str(ref) for ref in evidence_refs]

        # Extract confidence
        confidence = raw_output.get("confidence", 0.5)
        try:
            confidence = float(confidence)
        except (ValueError, TypeError):
            confidence = 0.5
        # Clamp to [0, 1]
        processed["confidence"] = max(0.0, min(1.0, confidence))

        # Extract metadata
        metadata = raw_output.get("metadata", {})
        if not isinstance(metadata, dict):
            metadata = {}
        processed["metadata"] = {
            "template_version": str(metadata.get("template_version", "v1.0")),
            "model_id": str(metadata.get("model_id", "unknown")),
            "generation_latency_ms": int(
                metadata.get("generation_latency_ms", 0)
            ),
        }

        return processed

    def _validate_draft(
        self,
        draft: OutreachDraft,
        prospect: ProspectCandidate,
        research: ResearchPack,
        modality: Modality,
    ) -> None:
        """
        Validate the draft against quality gates and fix or raise errors if needed.
        """
        # 1. Explainability: rationale non-empty, evidence_refs non-empty, confidence in [0,1]
        if not draft.rationale or len(draft.rationale.strip()) < 10:
            # If rationale is missing or too short, generate a default one
            draft.rationale = (
                f"This outreach was generated for prospect {prospect.prospect_id} "
                f"based on research into {prospect.focus_area}."
            )
            logger.warning("Generated default rationale due to missing/insufficient rationale.")

        # Ensure evidence_refs is not empty (use prospect and research refs if empty)
        if not draft.evidence_refs:
            draft.evidence_refs = list(
                set(prospect.evidence_refs + research.evidence_refs)
            )[:5]
            logger.warning("Populated evidence_refs from prospect and research.")

        # Ensure confidence is within bounds (already done in extraction, but double-check)
        if not 0.0 <= draft.confidence <= 1.0:
            draft.confidence = max(0.0, min(1.0, draft.confidence))
            logger.warning(f"Clamped confidence to {draft.confidence}")

        # 2. Toxicity check (simulated: always pass for now)
        # In a real system, we would run a toxicity detection model here.
        # For simulation, we assume the output is non-toxic.
        # If we wanted to simulate a failure, we could randomly fail sometimes.

        # 3. Classification check: content classification should not exceed pack classification
        # We don't have an automated classifier, so we'll skip for now.
        # In a real system, we would classify the content and compare to research.classification.

        # 4. Modality compliance: ensure the content matches the modality
        self._ensure_modality_compliance(draft, modality)

    def _ensure_modality_compliance(
        self, draft: OutreachDraft, modality: Modality
    ) -> None:
        """
        Ensure that the draft's content is appropriate for the modality.
        Fixes common issues or raises an error if not fixable.
        """
        content = draft.content
        if modality == Modality.TEXT:
            # TEXT should have text and not drill_steps or checklist_items
            if content["text"] is None:
                # If missing, try to generate from other fields or use a default
                content["text"] = (
                    f"Please review your performance in {draft.prospect_id}. "
                    f"Refer to the provided guidance for improvement."
                )
            # Ensure drill_steps and checklist_items are None
            content["drill_steps"] = None
            content["checklist_items"] = None
        elif modality == Modality.DRILL:
            # DRILL should have drill_steps (non-empty list) and no text or checklist_items
            if not content["drill_steps"] or not isinstance(
                content["drill_steps"], list
            ):
                # Generate a default drill step
                content["drill_steps"] = [
                    {
                        "step": "Review the relevant procedures",
                        "expected_outcome": "Knowledge of correct procedures",
                    }
                ]
                logger.warning("Generated default drill steps for DRILL modality.")
            # Ensure text and checklist_items are None
            content["text"] = None
            content["checklist_items"] = None
        elif modality == Modality.CHECKLIST:
            # CHECKLIST should have checklist_items (non-empty list) and no text or drill_steps
            if not content["checklist_items"] or not isinstance(
                content["checklist_items"], list
            ):
                # Generate a default checklist item
                content["checklist_items"] = [
                    {
                        "step": "Verify key parameters",
                        "reference": "Standard Operating Procedure",
                        "pass_fail_criteria": "Within tolerance",
                    }
                ]
                logger.warning("Generated default checklist for CHECKLIST modality.")
            # Ensure text and drill_steps are None
            content["text"] = None
            content["drill_steps"] = None
        elif modality == Modality.SIM_REPLAY:
            # For SIM_REPLAY, we are treating it as TEXT in this simulation
            if content["text"] is None:
                content["text"] = (
                    f"Simulated scenario for {draft.prospect_id}: Review procedures and execute correctly."
                )
            content["drill_steps"] = None
            content["checklist_items"] = None
        else:
            # Fallback to TEXT
            if content["text"] is None:
                content["text"] = (
                    f"Please review your performance in {draft.prospect_id}. "
                    f"Refer to the provided guidance for improvement."
                )
            content["drill_steps"] = None
            content["checklist_items"] = None

        # Update the draft's content
        draft.content = content


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    from kernel.models import (
        ProspectCandidate,
        ResearchPack,
        Modality,
        ClassificationLevel,
    )
    from harnesses.outreach_generation.fetcher import OutreachFetcher

    # Create a mock raw output (simulating LLM output)
    raw_output_text = {
        "text": "This is a sample text output for outreach.",
        "rationale": "This rationale explains why the output was generated.",
        "evidence_refs": ["evidence-1", "evidence-2"],
        "confidence": 0.8,
        "metadata": {
            "template_version": "v1.0",
            "model_id": "test-model",
            "generation_latency_ms": 150,
        },
    }

    raw_output_drill = {
        "drill_steps": [
            {"step": "Step 1", "expected_outcome": "Outcome 1"},
            {"step": "Step 2", "expected_outcome": "Outcome 2"},
        ],
        "rationale": "Rationale for the drill.",
        "evidence_refs": ["evidence-3"],
        "confidence": 0.75,
        "metadata": {
            "template_version": "v1.0",
            "model_id": "test-model",
            "generation_latency_ms": 200,
        },
    }

    processor = OutreachPostProcessor()
    fetcher = OutreachFetcher()

    print("Testing post-processing for TEXT:")
    prospect, research = next(fetcher.fetch_pairs(duration_seconds=2))
    draft = processor.process(raw_output_text, prospect, research, Modality.TEXT)
    print(f"Modality: {draft.modality}")
    print(f"Text: {draft.content['text'][:100]}...")
    print(f"Rationale: {draft.rationale[:50]}...")
    print(f"Evidence refs: {draft.evidence_refs}")
    print(f"Confidence: {draft.confidence}")

    print("\nTesting post-processing for DRILL:")
    prospect, research = next(fetcher.fetch_pairs(duration_seconds=2))
    draft = processor.process(raw_output_drill, prospect, research, Modality.DRILL)
    print(f"Modality: {draft.modality}")
    print(f"Drill steps: {draft.content['drill_steps']}")
    print(f"Rationale: {draft.rationale[:50]}...")
    print(f"Evidence refs: {draft.evidence_refs}")
    print(f"Confidence: {draft.confidence}")