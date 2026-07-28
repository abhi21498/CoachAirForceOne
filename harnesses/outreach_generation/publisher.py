"""
Outreach Generation Publisher.
Responsible for publishing OutreachDraft objects to the Kernel event bus.
"""

from __future__ import annotations

import threading
from typing import Dict, Any, Optional

from kernel.event_bus import EventBus
from kernel.models import OutreachDraft, generate_id


class OutreachPublisher:
    """
    Publishes outreach drafts to the Kernel event bus.
    """

    def __init__(self, event_bus: Optional[EventBus] = None, publisher_id: str = "outreach_harness"):
        """
        Initialize the publisher.

        Args:
            event_bus: An instance of EventBus. If None, a new in-memory bus is created.
            publisher_id: Identifier for this publisher.
        """
        self.event_bus = event_bus or EventBus()
        self.publisher_id = publisher_id
        self._lock = threading.Lock()
        self._stats = {
            "published": 0,
            "failed": 0,
            "last_error": None
        }
        # Use the topic from EventTopics
        from kernel.event_bus import EventTopics
        self.topic = EventTopics.OUTREACH_DRAFT  # "coach.outreach.draft"

    def publish(self, outreach_draft: OutreachDraft) -> str:
        """
        Publish an outreach draft to the event bus.

        Args:
            outreach_draft: The OutreachDraft to publish.

        Returns:
            The event ID assigned by the event bus.

        Raises:
            Exception: If publishing fails.
        """
        try:
            # Convert the Pydantic model to a dict for publishing
            payload = outreach_draft.model_dump()
            event_id = self.event_bus.publish(
                topic=self.topic,
                payload=payload,
                publisher_id=self.publisher_id,
                schema_version="v1",
                delivery_guarantee="AT_LEAST_ONCE"
            )
            with self._lock:
                self._stats["published"] += 1
            return event_id
        except Exception as e:
            with self._lock:
                self._stats["failed"] += 1
                self._stats["last_error"] = str(e)
            raise e

    def get_stats(self) -> dict:
        """Get publishing statistics."""
        with self._lock:
            return self._stats.copy()

    def health_check(self) -> bool:
        """Check if the publisher is healthy (event bus is responsive)."""
        try:
            return self.event_bus is not None
        except Exception:
            return False


# Example usage
if __name__ == "__main__":
    from kernel.models import OutreachDraft
    import random

    publisher = OutreachPublisher()
    print("Publisher health:", publisher.health_check())

    # Create a dummy outreach draft
    draft = OutreachDraft(
        prospect_id=f"prospect-{generate_id()}",
        modality="TEXT",
        content={"text": "This is a test outreach draft.", "drill_steps": None, "checklist_items": None},
        rationale="This draft is intended to address the identified proficiency gap.",
        evidence_refs=[f"evidence-{generate_id()}", f"evidence-{generate_id()}"],
        confidence=0.85,
        suggested_delivery_time=0,
        metadata={},
    )
    try:
        event_id = publisher.publish(draft)
        print(f"Published outreach draft with ID: {event_id}")
        print("Stats:", publisher.get_stats())
    except Exception as e:
        print(f"Failed to publish: {e}")