"""
State Machine Engine for Conversation Management Harness.
Implements the state transition logic for ConversationThread.
"""

from __future__ import annotations

from typing import Tuple, Optional

from kernel.models import ConversationThread, ThreadState

class ConversationStateMachine:
    """
    Encapsulates the state transition logic for a conversation thread.
    """

    @staticmethod
    def transition(
        thread: ConversationThread,
        event: str,
        event_data: Optional[dict] = None,
    ) -> Tuple[ThreadState, str]:
        """
        Process an event and return the new state and a description of what happened.

        Args:
            thread: The conversation thread to update.
            event: The event name (e.g., "DELIVERY_RECEIPT", "TRAINEE_ACK").
            event_data: Optional data associated with the event.

        Returns:
            A tuple (new_state, description) where new_state is the ThreadState after the transition,
            and description is a human-readable string explaining the transition.
        """
        old_state = thread.state
        new_state = old_state
        description = f"No transition for event {event} in state {old_state.value}"

        if event == "DELIVERY_RECEIPT":
            if old_state == ThreadState.PENDING_DELIVERY:
                # Guard: delivery must be successful (assumed by event)
                new_state = ThreadState.DELIVERED
                thread.delivered_at = event_data.get("timestamp") if event_data else None
                description = f"Advanced from {old_state.value} to {new_state.value} upon delivery receipt."

        elif event == "TRAINEE_ACK":
            if old_state == ThreadState.DELIVERED:
                new_state = ThreadState.ACKNOWLEDGED
                thread.acknowledged_at = event_data.get("timestamp") if event_data else None
                description = f"Advanced from {old_state.value} to {new_state.value} upon trainee acknowledgment."

        elif event == "CHECK_ACTIONS":
            # This event is used to check if we should move to ACTION_PENDING or COMPLETED
            if old_state == ThreadState.ACKNOWLEDGED:
                has_actions = len(thread.actions) > 0
                if has_actions:
                    new_state = ThreadState.ACTION_PENDING
                    description = f"Advanced from {old_state.value} to {new_state.value} because there are actions to complete."
                else:
                    new_state = ThreadState.COMPLETED
                    description = f"Advanced from {old_state.value} to {new_state.value} because there are no actions."

        elif event == "ACTION_COMPLETED":
            if old_state == ThreadState.ACTION_PENDING:
                # Check if all actions are completed
                all_done = all(
                    action.get("status") == "COMPLETED"
                    for action in thread.actions
                )
                if all_done:
                    new_state = ThreadState.COMPLETED
                    description = f"Advanced from {old_state.value} to {new_state.value} because all actions are completed."
                else:
                    # Still waiting for other actions
                    description = f"Received action completion, but still waiting for other actions. Remaining: {sum(1 for a in thread.actions if a.get('status') != 'COMPLETED')}"
                    new_state = old_state  # stay in ACTION_PENDING

        elif event == "REMINDER_TIMEOUT":
            if old_state == ThreadState.ACTION_PENDING:
                # Check if any action is overdue and we've sent 2 reminders
                # For simplicity, we'll just escalate if any action is overdue (in reality we'd check reminder count)
                overdue = any(
                    action.get("status") != "COMPLETED" and
                    action.get("due_date", 0) < (event_data.get("current_time", 0) if event_data else 0)
                    for action in thread.actions
                )
                if overdue:
                    new_state = ThreadState.ESCALATED
                    thread.escalation_level = (thread.escalation_level or 0) + 1
                    description = f"Escalated to {new_state.value} due to overdue action(s)."
                else:
                    description = f"Reminder timeout but no overdue actions. Staying in {old_state.value}."
                    new_state = old_state

        elif event == "SUPERVISOR_RESOLVE":
            if old_state == ThreadState.ESCALATED:
                # Supervisor has resolved the escalation (e.g., by extending due date or reassigning)
                new_state = ThreadState.COMPLETED  # or maybe back to ACTION_PENDING? We'll go to COMPLETED for simplicity.
                description = f"Escalation resolved by supervisor. Moving to {new_state.value}."
                # Optionally reset escalation level? We'll keep it for record.

        elif event == "CLOSE_THREAD":
            if old_state in (ThreadState.COMPLETED, ThreadState.ESCALATED):
                new_state = ThreadState.CLOSED
                description = f"Closed thread from {old_state.value} to {new_state.value}."
            else:
                description = f"Cannot close thread from state {old_state.value}. Must be COMPLETED or ESCALATED first."

        else:
            # Unknown event
            description = f"Unknown event {event} received in state {old_state.value}. No transition."

        # Update the thread's state if changed
        if new_state != old_state:
            thread.state = new_state
            # Optionally, we could emit a state change event here, but the harness will handle that.

        return new_state, description

    @staticmethod
    def get_possible_transitions(state: ThreadState) -> list[str]:
        """
        Return a list of events that can trigger a transition from the given state.
        """
        if state == ThreadState.PENDING_DELIVERY:
            return ["DELIVERY_RECEIPT"]
        elif state == ThreadState.DELIVERED:
            return ["TRAINEE_ACK"]
        elif state == ThreadState.ACKNOWLEDGED:
            return ["CHECK_ACTIONS"]
        elif state == ThreadState.ACTION_PENDING:
            return ["ACTION_COMPLETED", "REMINDER_TIMEOUT"]
        elif state == ThreadState.ESCALATED:
            return ["SUPERVISOR_RESOLVE", "CLOSE_THREAD"]
        elif state == ThreadState.COMPLETED:
            return ["CLOSE_THREAD"]
        elif state == ThreadState.CLOSED:
            return []  # terminal state
        else:
            return []


# Example usage and simple test
if __name__ == "__main__":
    from harnesses.conversation_management.fetcher import ConversationFetcher
    from harnesses.conversation_management.factory import ThreadFactory
    from kernel.models import OutreachDraft, ReviewDecision, Modality, ReviewAction, ReviewRole, ThreadState, generate_id, now_ms

    # Create a mock draft and decision with some actions
    draft = OutreachDraft(
        draft_id=f"draft-{generate_id()[:8]}",
        prospect_id=f"prospect-{generate_id()[:8]}",
        modality=Modality.DRILL,
        content={
            "drill_steps": [
                {"step": "Takeoff", "expected_outcome": "Smooth takeoff"},
                {"step": "Level off", "expected_outcome": "Maintain altitude"},
            ]
        },
        rationale="Test rationale",
        evidence_refs=[],
        confidence=0.8,
        suggested_delivery_time=now_ms(),
        metadata={},
    )
    decision = ReviewDecision(
        decision_id=f"decision-{generate_id()[:8]}",
        draft_id=draft.draft_id,
        reviewer_id=f"reviewer-{generate_id()[:8]}",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        modified_content=None,
        rationale="Approved for test",
        timestamp=now_ms(),
        audit_hash="",
    )
    factory = ThreadFactory()
    thread = factory.create_thread(decision, draft)
    print(f"Initial thread state: {thread.state.value}")

    sm = ConversationStateMachine()

    # Simulate delivery receipt
    new_state, desc = sm.transition(thread, "DELIVERY_RECEIPT", {"timestamp": now_ms()})
    print(f"After DELIVERY_RECEIPT: {new_state.value} - {desc}")

    # Simulate trainee ack
    new_state, desc = sm.transition(thread, "TRAINEE_ACK", {"timestamp": now_ms()})
    print(f"After TRAINEE_ACK: {new_state.value} - {desc}")

    # Check actions (should go to ACTION_PENDING because we have drill steps)
    new_state, desc = sm.transition(thread, "CHECK_ACTIONS")
    print(f"After CHECK_ACTIONS: {new_state.value} - {desc}")

    # Simulate completing all actions
    # First, mark actions as completed
    for action in thread.actions:
        action["status"] = "COMPLETED"
        action["completed_at"] = now_ms()
    new_state, desc = sm.transition(thread, "ACTION_COMPLETED")
    print(f"After ACTION_COMPLETED: {new_state.value} - {desc}")

    # Now try to close
    new_state, desc = sm.transition(thread, "CLOSE_THREAD")
    print(f"After CLOSE_THREAD: {new_state.value} - {desc}")