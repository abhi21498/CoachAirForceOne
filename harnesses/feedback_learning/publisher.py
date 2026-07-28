"""
Feedback/Learning Publisher.
Publishes LearningEvent to the Kernel event bus.
"""

from __future__ import annotations

import uuid
import time
from typing import Dict, Any, Optional, List

from kernel.event_bus import EventBus
from kernel.models import LearningEvent, UpdateType


class LearningEventPublisher:
    """
    Publishes LearningEvent objects to the event bus.
    """

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus or EventBus()
        self._topic = "coach.learning.event"

    def publish(
        self,
        thread_id: str,
        prospect_id: str,
        focus_area: str,
        reward: float,
        reward_components: Dict[str, float],
        triggered_update: UpdateType,
        update_details: Dict[str, Any],
        confidence: float = 0.8,
        evidence_refs: Optional[List[str]] = None,
    ) -> str:
        """
        Create and publish a LearningEvent.
        Returns the event_id.
        """
        event_id = str(uuid.uuid4())
        event = LearningEvent(
            event_id=event_id,
            thread_id=thread_id,
            prospect_id=prospect_id,
            focus_area=focus_area,
            reward=reward,
            reward_components=reward_components,
            triggered_update=triggered_update,
            update_details=update_details,
            confidence=confidence,
            evidence_refs=evidence_refs or [],
        )
        # Publish
        self.event_bus.publish(self._topic, event)
        return event_id

    def publish_none(
        self,
        thread_id: str,
        prospect_id: str,
        focus_area: str,
        reward: float,
        reward_components: Dict[str, float],
        confidence: float = 0.5,
    ) -> str:
        """
        Convenience method to publish a LearningEvent with no triggered update.
        """
        return self.publish(
            thread_id=thread_id,
            prospect_id=prospect_id,
            focus_area=focus_area,
            reward=reward,
            reward_components=reward_components,
            triggered_update=UpdateType.NONE,
            update_details={},
            confidence=confidence,
        )