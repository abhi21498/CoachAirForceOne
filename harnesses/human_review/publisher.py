"""
Human Review Publisher.
Publishes ReviewDecision objects to the Kernel event bus.
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, Optional

from kernel.event_bus import EventBus
from kernel.models import (
    ReviewDecision,
    now_ms,
)

class HumanReviewPublisher:
    """
    Publishes ReviewDecision events to the event bus.
    """

    def __init__(self, event_bus: Optional[EventBus] = None, publisher_id: str = "human_review_harness"):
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

    def publish(self, decision: 'ReviewDecision') -> str:
        """
        Publish a review decision to the event bus.

        Args:
            decision: The ReviewDecision to publish.

        Returns:
            The event ID of the published event.
        """
        try:
            # Compute the audit_hash as per the LLD:
            # audit_hash = SHA256(decision_id + draft_id + reviewer_id + action + rationale + timestamp)
            # Note: The timestamp is an integer (milliseconds since epoch).
            # We'll concatenate the strings and then hash.
            # Ensure we use the string value of the action enum.
            action_str = decision.action.value if hasattr(decision.action, 'value') else str(decision.action)
            hash_input = (
                decision.decision_id +
                decision.draft_id +
                decision.reviewer_id +
                action_str +
                decision.rationale +
                str(decision.timestamp)
            )
            audit_hash = hashlib.sha256(hash_input.encode()).hexdigest()
            decision.audit_hash = audit_hash

            # Convert the decision to a dictionary for publishing
            # We'll use the model's dict method (Pydantic)
            payload = decision.model_dump()

            # Publish to the review.decision topic
            event_id = self.event_bus.publish(
                topic="coach.review.decision",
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
            # In a real system, we might want to re-raise or handle differently
            raise e

    def get_stats(self) -> Dict[str, Any]:
        """
        Get the publishing statistics.

        Returns:
            A dictionary with statistics.
        """
        return self._stats.copy()


# Example usage and simple test
if __name__ == "__main__":
    from kernel.models import ReviewDecision, ReviewAction, ReviewRole
    import uuid

    publisher = HumanReviewPublisher()

    # Create a mock decision
    decision = ReviewDecision(
        decision_id=str(uuid.uuid4()),
        draft_id="draft-123",
        reviewer_id="reviewer-001",
        role=ReviewRole.INSTRUCTOR,
        action=ReviewAction.APPROVE,
        rationale="This is a test rationale.",
        timestamp=1234567890,
        audit_hash="",  # Will be filled by publish
    )

    print("Testing publisher:")
    try:
        event_id = publisher.publish(decision)
        print(f"Published decision with event ID: {event_id}")
        print(f"Audit hash: {decision.audit_hash}")
        stats = publisher.get_stats()
        print(f"Publisher stats: {stats}")
    except Exception as e:
        print(f"Failed to publish: {e}")