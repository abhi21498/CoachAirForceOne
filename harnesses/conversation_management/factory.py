"""
Conversation Thread Factory.
Creates ConversationThread from ReviewDecision and OutreachDraft.
"""

from __future__ import annotations

from typing import List, Dict, Any, Tuple, Optional

from kernel.models import (
    ConversationThread,
    OutreachDraft,
    ReviewDecision,
    Modality,
    ThreadState,
    generate_id,
    now_ms,
)

class ThreadFactory:
    """
    Factory for creating ConversationThread instances.
    """

    def __init__(self):
        pass

    def create_thread(
        self,
        decision: ReviewDecision,
        draft: OutreachDraft,
        trainee_id: Optional[str] = None,
        ip_id: Optional[str] = None,
    ) -> ConversationThread:
        """
        Create a new ConversationThread from an approved decision and its draft.

        Args:
            decision: The ReviewDecision (must be APPROVE).
            draft: The OutreachDraft associated with the decision.
            trainee_id: The trainee ID. If None, will be derived from draft.prospect_id (simulated).
            ip_id: The instructor pilot ID. If None, will be generated (simulated).

        Returns:
            A new ConversationThread in PENDING_DELIVERY state.
        """
        # In a real system, we would call Kernel REST to get trainee_id and ip_id.
        # For simulation, we'll derive trainee_id from prospect_id (or generate) and generate ip_id.
        if trainee_id is None:
            # Simulate: trainee_id is part of prospect_id? We'll just generate.
            trainee_id = f"trainee-{generate_id()[:8]}"
        if ip_id is None:
            ip_id = f"ip-{generate_id()[:8]}"

        # Extract actions from draft based on modality
        actions = self._extract_actions(draft)

        # Create the thread
        thread = ConversationThread(
            thread_id=f"thread-{generate_id()[:8]}",
            prospect_id=draft.prospect_id,
            trainee_id=trainee_id,
            ip_id=ip_id,
            draft_id=draft.draft_id,
            state=ThreadState.PENDING_DELIVERY,  # ThreadState is imported from kernel.models
            created_at=now_ms(),
            delivered_at=None,
            acknowledged_at=None,
            actions=actions,
            qa_pairs=[],  # empty initially
            escalation_level=0,
        )
        return thread

    def _extract_actions(self, draft: OutreachDraft) -> List[Dict[str, Any]]:
        """
        Convert draft modality and content into a list of action items.

        Args:
            draft: The OutreachDraft.

        Returns:
            List of action dictionaries (each action is a dict with keys: 
                action_id, type, description, due_date, owner, status, evidence,
                reminder_count, last_reminder_at).
        """
        actions: list[dict] = []
        modality = draft.modality
        content = draft.content
        base_due = draft.suggested_delivery_time + 86400000  # default 1 day after suggested delivery time

        if modality == Modality.TEXT:
            actions.append({
                "action_id": f"action-{generate_id()[:8]}",
                "type": "READ",
                "description": "Review the coaching feedback and acknowledge understanding.",
                "due_date": base_due,
                "owner": draft.prospect_id,  # trainee will be owner
                "status": "PENDING",
                "evidence": None,
                "reminder_count": 0,
                "last_reminder_at": None,
            })
        elif modality == Modality.DRILL:
            # Each drill step becomes an action
            drill_steps = content.get("drill_steps", [])
            for i, step in enumerate(drill_steps):
                actions.append({
                    "action_id": f"action-{generate_id()[:8]}",
                    "type": "DRILL_STEP",
                    "description": f"Execute drill step: {step.get('step', 'Unknown step')}",
                    "due_date": base_due + (i * 3600000),  # stagger by 1 hour each
                    "owner": draft.prospect_id,
                    "status": "PENDING",
                    "evidence": None,
                    "reminder_count": 0,
                    "last_reminder_at": None,
                })
        elif modality == Modality.CHECKLIST:
            checklist_items = content.get("checklist_items", [])
            for i, item in enumerate(checklist_items):
                actions.append({
                    "action_id": f"action-{generate_id()[:8]}",
                    "type": "CHECKLIST_ITEM",
                    "description": f"Complete checklist item: {item.get('step', 'Unknown item')}",
                    "due_date": base_due + (i * 1800000),  # 30 minutes each
                    "owner": draft.prospect_id,
                    "status": "PENDING",
                    "evidence": None,
                    "reminder_count": 0,
                    "last_reminder_at": None,
                })
        elif modality == Modality.SIM_REPLAY:
            actions.append({
                "action_id": f"action-{generate_id()[:8]}",
                "type": "SIM_REPLAY",
                "description": "Complete the simulator replay scenario.",
                "due_date": base_due,
                "owner": draft.prospect_id,
                "status": "PENDING",
                "evidence": None,
                "reminder_count": 0,
                "last_reminder_at": None,
            })
        else:
            # Fallback
            actions.append({
                "action_id": f"action-{generate_id()[:8]}",
                "type": "UNKNOWN",
                "description": "Complete the assigned training.",
                "due_date": base_due,
                "owner": draft.prospect_id,
                "status": "PENDING",
                "evidence": None,
                "reminder_count": 0,
                "last_reminder_at": None,
            })
        return actions


# Example usage and simple test
if __name__ == "__main__":
    from harnesses.conversation_management.fetcher import ConversationFetcher

    f = ConversationFetcher(decision_count=2)
    factory = ThreadFactory()
    for decision, draft in f.fetch_batch(batch_size=5):
        if decision.action.name != "APPROVE":
            continue
        thread = factory.create_thread(decision, draft)
        print(f"Created thread {thread.thread_id} for prospect {thread.prospect_id}")
        print(f"  State: {thread.state}")
        print(f"  Actions: {len(thread.actions)}")
        for act in thread.actions:
            print(f"    - {act['type']}: {act['description']} (due: {act['due_date']})")