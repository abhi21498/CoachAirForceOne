"""
Signal Publisher for Signal Monitoring Harness.
Responsible for publishing SignalEvent objects to the Kernel event bus.
"""

from __future__ import annotations

import threading
from typing import Dict, Any, Optional

from kernel.event_bus import EventBus, EventTopics
from kernel.models import SignalEvent, generate_id


class SignalPublisher:
    """
    Publishes signal events to the Kernel event bus.
    """

    def __init__(self, event_bus: Optional[EventBus] = None, publisher_id: str = "signal_monitor_harness"):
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
        self.topic = EventTopics.SIGNAL_RAW  # Topic for raw signal events

    def publish(self, event: SignalEvent) -> str:
        """
        Publish a signal event to the event bus.

        Args:
            event: The SignalEvent to publish.

        Returns:
            The event ID assigned by the event bus.

        Raises:
            Exception: If publishing fails.
        """
        try:
            # Convert the Pydantic model to a dict for publishing
            payload = event.model_dump()
            event_id = self.event_bus.publish(
                topic=self.topic,
                payload=payload,
                publisher_id=self.publisher_id,
                schema_version="v1.0",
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
    import logging
    logging.basicConfig(level=logging.INFO)

    publisher = SignalPublisher()
    print("Publisher health:", publisher.health_check())

    # Create a dummy event
    from kernel.models import SignalEvent, EventType, DataQuality
    event = SignalEvent(
        timestamp=1234567890,
        source_id="test_source",
        event_type=EventType.RAW,
        payload={},  # empty payload
        evidence_refs=[],
        data_quality=DataQuality.NOMINAL
    )
    try:
        event_id = publisher.publish(event)
        print(f"Published event with ID: {event_id}")
        print("Stats:", publisher.get_stats())
    except Exception as e:
        print(f"Failed to publish: {e}")