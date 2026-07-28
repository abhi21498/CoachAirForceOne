"""
Publisher for Conversation Management Harness.
Publishes events to the Kernel event bus.
"""

from __future__ import annotations

from typing import Dict, Any, Optional

from kernel.event_bus import EventBus
from kernel.models import OutreachDraft, ReviewDecision, ThreadState, generate_id, now_ms

class ConversationPublisher:
    """
    Publishes conversation management events to the event bus.
    """

    def __init__(self, event_bus: Optional[EventBus] = None, publisher_id: str = "conversation_management_harness"):
        """
        Initialize the publisher.

        Args:
            event_bus: The event bus to publish to. If None, a new one is created.
            publisher_id: The ID of the publisher.
        """
        self.event_bus = event_bus or EventBus()
        self.publisher_id = publisher_id
        self._stats = {
            "published": 0,
            "failed": 0,
            "last_error": None,
        }

    def _publish(self, topic: str, payload: Dict[str, Any]) -> str:
        """
        Internal method to publish to the event bus and update stats.

        Args:
            topic: The topic to publish to.
            payload: The payload to publish.

        Returns:
            The event ID of the published event.
        """
        try:
            event_id = self.event_bus.publish(
                topic=topic,
                payload=payload,
                publisher_id=self.publisher_id,
                schema_version="v1",
            )
            self._stats["published"] += 1
            self._stats["last_error"] = None
            return event_id
        except Exception as e:
            self._stats["failed"] += 1
            self._stats["last_error"] = str(e)
            # Re-raise to let the caller handle it
            raise e

    def publish_thread_created(self, thread: 'ConversationThread', draft: OutreachDraft, decision: ReviewDecision) -> str:
        """
        Publish a thread.created event.

        Args:
            thread: The conversation thread that was created.
            draft: The OutreachDraft associated with the thread.
            decision: The ReviewDecision that led to the thread creation.

        Returns:
            The event ID.
        """
        payload = {
            "thread_id": thread.thread_id,
            "prospect_id": thread.prospect_id,
            "trainee_id": thread.trainee_id,
            "ip_id": thread.ip_id,
            "draft_id": thread.draft_id,
            "state": thread.state.value,
            "created_at": thread.created_at,
        }
        topic = "coach.thread.created"
        return self._publish(topic, payload)

    def publish_thread_state_changed(self, thread: 'ConversationThread', old_state: ThreadState, new_state: ThreadState, trigger: str) -> str:
        """
        Publish a thread.state_changed event.

        Args:
            thread: The conversation thread.
            old_state: The previous state.
            new_state: The new state.
            trigger: The event that triggered the change (e.g., "DELIVERY_RECEIPT").

        Returns:
            The event ID.
        """
        payload = {
            "thread_id": thread.thread_id,
            "old_state": old_state.value,
            "new_state": new_state.value,
            "trigger": trigger,
            "timestamp": now_ms(),
        }
        topic = "coach.thread.state_changed"
        return self._publish(topic, payload)

    def publish_thread_delivered(self, thread: 'ConversationThread', channel: str, delivery_receipt: str) -> str:
        """
        Publish a thread.delivered event.

        Args:
            thread: The conversation thread.
            channel: The delivery channel used.
            delivery_receipt: A receipt or message ID from the delivery system.

        Returns:
            The event ID.
        """
        payload = {
            "thread_id": thread.thread_id,
            "channel": channel,
            "timestamp": now_ms(),
            "delivery_receipt": delivery_receipt,
        }
        topic = "coach.thread.delivered"
        return self._publish(topic, payload)

    def publish_thread_acknowledged(self, thread: 'ConversationThread', trainee_id: str) -> str:
        """
        Publish a thread.acknowledged event.

        Args:
            thread: The conversation thread.
            trainee_id: The ID of the trainee who acknowledged.

        Returns:
            The event ID.
        """
        payload = {
            "thread_id": thread.thread_id,
            "trainee_id": trainee_id,
            "timestamp": now_ms(),
        }
        topic = "coach.thread.acknowledged"
        return self._publish(topic, payload)

    def publish_action_created(self, thread: 'ConversationThread', action: Dict[str, Any]) -> str:
        """
        Publish an action.created event.

        Args:
            thread: The conversation thread.
            action: The action dictionary that was created.

        Returns:
            The event ID.
        """
        payload = {
            "action_id": action.get("action_id"),
            "thread_id": thread.thread_id,
            "type": action.get("type"),
            "description": action.get("description"),
            "due_date": action.get("due_date"),
            "owner": action.get("owner"),
        }
        topic = "coach.action.created"
        return self._publish(topic, payload)

    def publish_action_completed(self, thread: 'ConversationThread', action: Dict[str, Any], evidence: Optional[Any] = None) -> str:
        """
        Publish an action.completed event.

        Args:
            thread: The conversation thread.
            action: The action dictionary that was completed.
            evidence: Optional evidence provided by the trainee.

        Returns:
            The event ID.
        """
        payload = {
            "action_id": action.get("action_id"),
            "thread_id": thread.thread_id,
            "trainee_id": thread.trainee_id,
            "completed_at": action.get("completed_at", now_ms()),
            "evidence": evidence,
        }
        topic = "coach.action.completed"
        return self._publish(topic, payload)

    def publish_question_posted(self, thread: 'ConversationThread', question: Dict[str, Any]) -> str:
        """
        Publish a question.posted event.

        Args:
            thread: The conversation thread.
            question: The question dictionary that was posted.

        Returns:
            The event ID.
        """
        payload = {
            "question_id": question.get("question_id"),
            "thread_id": thread.thread_id,
            "trainee_id": question.get("trainee_id"),
            "text": question.get("question_text"),
            "timestamp": question.get("timestamp"),
        }
        topic = "coach.question.posted"
        return self._publish(topic, payload)

    def publish_question_answered(self, thread: 'ConversationThread', question: Dict[str, Any], answer: Dict[str, Any]) -> str:
        """
        Publish a question.answered event.

        Args:
            thread: The conversation thread.
            question: The question dictionary that was answered.
            answer: The answer dictionary (we can construct from the question and answer text).

        Returns:
            The event ID.
        """
        payload = {
            "answer_id": f"ans-{question.get('question_id')}",
            "question_id": question.get("question_id"),
            "thread_id": thread.thread_id,
            "ip_id": question.get("ip_id"),
            "text": question.get("answer_text"),
            "timestamp": question.get("answered_at"),
        }
        topic = "coach.question.answered"
        return self._publish(topic, payload)

    def publish_thread_closed(self, thread: 'ConversationThread', final_state: ThreadState, closure_reason: str) -> str:
        """
        Publish a thread.closed event.

        Args:
            thread: The conversation thread.
            final_state: The final state of the thread (should be CLOSED).
            closure_reason: A reason for closure (e.g., "All actions completed", "Escalation resolved").

        Returns:
            The event ID.
        """
        payload = {
            "thread_id": thread.thread_id,
            "final_state": final_state.value,
            "closed_at": now_ms(),
            "closure_reason": closure_reason,
        }
        topic = "coach.thread.closed"
        return self._publish(topic, payload)

    def get_stats(self) -> Dict[str, Any]:
        """
        Get publishing statistics.

        Returns:
            A dictionary with statistics.
        """
        return self._stats.copy()


# Example usage and simple test
if __name__ == "__main__":
    from kernel.models import OutreachDraft, ReviewDecision, Modality, ReviewAction, ReviewRole, ThreadState, generate_id, now_ms
    from harnesses.conversation_management.factory import ThreadFactory

    # Create a minimal thread
    draft = OutreachDraft(
        draft_id=f"draft-{generate_id()[:8]}",
        prospect_id=f"prospect-{generate_id()[:8]}",
        modality=Modality.TEXT,
        content={"text": "Sample"},
        rationale="Test",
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
        rationale="Approved",
        timestamp=now_ms(),
        audit_hash="",
    )
    factory = ThreadFactory()
    thread = factory.create_thread(decision, draft)

    publisher = ConversationPublisher()
    # Publish thread created
    try:
        eid = publisher.publish_thread_created(thread, draft, decision)
        print(f"Published thread.created: {eid}")
    except Exception as e:
        print(f"Failed to publish: {e}")

    # Simulate a state change
    old_state = thread.state
    thread.state = ThreadState.DELIVERED
    try:
        eid = publisher.publish_thread_state_changed(thread, old_state, thread.state, "DELIVERY_RECEIPT")
        print(f"Published thread.state_changed: {eid}")
    except Exception as e:
        print(f"Failed to publish: {e}")

    # Print stats
    print(f"Publisher stats: {publisher.get_stats()}")