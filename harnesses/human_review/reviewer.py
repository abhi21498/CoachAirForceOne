"""
Human Reviewer.
Simulates a human reviewer making a decision on an OutreachDraft.
"""

from __future__ import annotations

import random
from typing import Any, Dict, Tuple, Optional

from kernel.models import (
    OutreachDraft,
    ReviewDecision,
    ReviewAction,
    ReviewRole,
    generate_id,
    now_ms,
)

class HumanReviewReviewer:
    """
    Simulates a human reviewer (Instructor Pilot) making a decision on an outreach draft.
    """

    def __init__(self, reviewer_id: Optional[str] = None, role: ReviewRole = ReviewRole.INSTRUCTOR):
        """
        Initialize the reviewer.

        Args:
            reviewer_id: The ID of the reviewer. If None, a random ID is generated.
            role: The role of the reviewer (default: INSTRUCTOR).
        """
        self.reviewer_id = reviewer_id or f"reviewer-{generate_id()[:8]}"
        self.role = role
        # Define the probabilities for each action (must sum to 1.0)
        self.action_probabilities = {
            ReviewAction.APPROVE: 0.5,
            ReviewAction.EDIT: 0.2,
            ReviewAction.REJECT: 0.2,
            ReviewAction.DEFER: 0.1,
        }

    def review(self, draft: OutreachDraft) -> ReviewDecision:
        """
        Review the draft and return a decision.

        Args:
            draft: The OutreachDraft to review.

        Returns:
            A ReviewDecision object.
        """
        # Choose an action based on probabilities
        action = self._choose_action()

        # Initialize the decision with common fields
        decision = ReviewDecision(
            draft_id=draft.draft_id,
            reviewer_id=self.reviewer_id,
            role=self.role,
            action=action,
            rationale="",  # Will be filled below
            timestamp=now_ms(),
        )

        # Generate rationale and potentially modified content based on the action
        if action == ReviewAction.APPROVE:
            decision.rationale = (
                f"The outreach draft for prospect {draft.prospect_id} is approved as-is. "
                f"It is clear, concise, and appropriate for the trainee."
            )
            # No modified content for APPROVE
            decision.modified_content = None

        elif action == ReviewAction.EDIT:
            # Generate edited content
            edited_content, edit_rationale = self._edit_content(draft.content, draft.modality)
            decision.rationale = (
                f"The outreach draft for prospect {draft.prospect_id} requires edits to improve clarity and correctness. "
                f"{edit_rationale}"
            )
            # For EDIT, we include the modified content in the decision
            # Note: We need to create a new OutreachDraft object with the edited content
            # We'll copy the original draft and replace the content
            edited_draft = OutreachDraft(
                prospect_id=draft.prospect_id,
                modality=draft.modality,
                content=edited_content,
                rationale=draft.rationale,  # Keep the original rationale? Or update? We'll keep original for now.
                evidence_refs=draft.evidence_refs,
                confidence=draft.confidence,
                suggested_delivery_time=draft.suggested_delivery_time,
                metadata=draft.metadata,
            )
            decision.modified_content = edited_draft

        elif action == ReviewAction.REJECT:
            decision.rationale = (
                f"The outreach draft for prospect {draft.prospect_id} is rejected due to inappropriate content or inaccuracies. "
                f"It does not meet the standards for trainee communication."
            )
            decision.modified_content = None

        else:  # DEFER
            decision.rationale = (
                f"The outreach draft for prospect {draft.prospect_id} is deferred for further review. "
                f"More information is needed before a decision can be made."
            )
            decision.modified_content = None

        return decision

    def _choose_action(self) -> ReviewAction:
        """
        Choose an action based on the predefined probabilities.

        Returns:
            A ReviewAction.
        """
        rand = random.random()
        cumulative = 0.0
        for action, prob in self.action_probabilities.items():
            cumulative += prob
            if rand < cumulative:
                return action
        # Fallback (should not happen if probabilities sum to 1)
        return ReviewAction.APPROVE

    def _edit_content(
        self, content: Dict[str, Any], modality: 'Modality'
    ) -> Tuple[Dict[str, Any], str]:
        """
        Generate edited content for the given modality and return the edited content and a rationale for the edits.

        Args:
            content: The original content.
            modality: The modality of the content.

        Returns:
            A tuple (edited_content, edit_rationale)
        """
        # We'll make simple edits based on the modality
        if modality == 'Modality.TEXT':
            # For text, we might add a sentence or clarify
            edited = content.copy()
            if "text" in edited and edited["text"] is not None:
                edited["text"] = edited["text"].strip() + " Please ensure to follow all safety procedures."
                rationale = "Added a reminder about safety procedures."
            else:
                # If text is None, we'll set a default
                edited["text"] = "Please review the standard operating procedures for this maneuver."
                rationale = "Provided default text as original was missing."
            return edited, rationale

        elif modality == 'Modality.DRILL':
            # For drill, we might adjust a step or expected outcome
            edited = content.copy()
            if "drill_steps" in edited and edited["drill_steps"] is not None:
                # We'll just add a note to the first step
                if len(edited["drill_steps"]) > 0:
                    edited["drill_steps"][0]["expected_outcome"] = edited["drill_steps"][0]["expected_outcome"] + " with minimal deviation."
                    rationale = "Clarified the expected outcome for the first step."
                else:
                    # If no steps, add one
                    edited["drill_steps"] = [{"step": "Perform the maneuver", "expected_outcome": "Execute within tolerances"}]
                    rationale = "Added a drill step as none were present."
            else:
                edited["drill_steps"] = [{"step": "Perform the maneuver", "expected_outcome": "Execute within tolerances"}]
                rationale = "Added a drill step as none were present."
            return edited, "Clarified drill steps and expected outcomes."

        elif modality == 'Modality.CHECKLIST':
            # For checklist, we might adjust a reference or pass/fail criteria
            edited = content.copy()
            if "checklist_items" in edited and edited["checklist_items"] is not None:
                if len(edited["checklist_items"]) > 0:
                    edited["checklist_items"][0]["pass_fail_criteria"] = edited["checklist_items"][0]["pass_fail_criteria"] + " (verified)"
                    rationale = "Updated pass/fail criteria for the first item to include verification."
                else:
                    # If no items, add one
                    edited["checklist_items"] = [{
                        "step": "Verify configuration",
                        "reference": "Flight Manual",
                        "pass_fail_criteria": "Set to correct position"
                    }]
                    rationale = "Added a checklist item as none were present."
            else:
                edited["checklist_items"] = [{
                    "step": "Verify configuration",
                    "reference": "Flight Manual",
                    "pass_fail_criteria": "Set to correct position"
                }]
                rationale = "Added a checklist item as none were present."
            return edited, "Updated checklist items for clarity."

        else:  # SIM_REPLAY
            # For sim replay, we might adjust the scenario description or desired actions
            edited = content.copy()
            if "text" in edited and edited["text"] is not None:
                # We'll append a note about debrief
                edited["text"] = edited["text"].strip() + " Debrief: Focus on timely execution."
                rationale = "Added a debrief note to the scenario description."
            else:
                edited["text"] = "Scenario: Practice emergency procedure. Debrief: Focus on timely execution."
                rationale = "Provided default scenario text as original was missing."
            return edited, "Enhanced scenario description with debrief focus."


# Example usage and simple test
if __name__ == "__main__":
    from harnesses.human_review.fetcher import HumanReviewFetcher

    reviewer = HumanReviewReviewer()
    fetcher = HumanReviewFetcher()

    print("Testing reviewer with a few drafts:")
    for i, draft in enumerate(fetcher.fetch_drafts(duration_seconds=2)):
        if i >= 3:  # Just test 3 drafts
            break
        decision = reviewer.review(draft)
        print(f"\nDraft {i+1}:")
        print(f"  Prospect ID: {draft.prospect_id}")
        print(f"  Modality: {draft.modality.value}")
        print(f"  Decision: {decision.action.value}")
        print(f"  Rationale: {decision.rationale[:100]}...")
        if decision.modified_content:
            print(f"  Has modified content: Yes")
        else:
            print(f"  Has modified content: No")