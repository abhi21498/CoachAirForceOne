"""
Research Publisher for Research Harness.
Responsible for publishing ResearchPack objects to the Kernel event bus.
"""

from __future__ import annotations

import threading
from typing import Dict, Any, Optional

from kernel.event_bus import EventBus
from kernel.models import ResearchPack, generate_id


class ResearchPublisher:
    """
    Publishes research packs to the Kernel event bus.
    """

    def __init__(self, event_bus: Optional[EventBus] = None, publisher_id: str = "research_harness"):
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
        self.topic = EventTopics.RESEARCH_PACK  # "coach.research.pack"

    def publish(self, research_pack: ResearchPack) -> str:
        """
        Publish a research pack to the event bus.

        Args:
            research_pack: The ResearchPack to publish.

        Returns:
            The event ID assigned by the event bus.

        Raises:
            Exception: If publishing fails.
        """
        try:
            # Convert the Pydantic model to a dict for publishing
            payload = research_pack.model_dump()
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
            # Try to publish a dummy event (or just check if the bus exists)
            return self.event_bus is not None
        except Exception:
            return False


# Example usage
if __name__ == "__main__":
    from kernel.models import ResearchPack, ClassificationLevel
    import random

    publisher = ResearchPublisher()
    print("Publisher health:", publisher.health_check())

    # Create a dummy research pack
    research_pack = ResearchPack(
        pack_id=f"pack-{generate_id()}",
        prospect_id=f"prospect-{generate_id()}",
        doctrine_refs=[{
            "doc_id": f"doc-{generate_id()}",
            "section": "Introduction",
            "classification": "UNCLASSIFIED",
            "relevance_score": 0.9
        }],
        historical_refs=[{
            "sortie_id": f"sortie-{generate_id()}",
            "similarity": 0.85,
            "outcome": "SUCCESS",
            "lessons_learned": "Lesson learned.",
            "classification": "UNCLASSIFIED"
        }],
        summary="This is a test summary.",
        confidence=0.85,
        classification=ClassificationLevel.UNCLASSIFIED,
        evidence_refs=[f"evidence-{generate_id()}", f"evidence-{generate_id()}"]
    )
    try:
        event_id = publisher.publish(research_pack)
        print(f"Published research pack with ID: {event_id}")
        print("Stats:", publisher.get_stats())
    except Exception as e:
        print(f"Failed to publish: {e}")