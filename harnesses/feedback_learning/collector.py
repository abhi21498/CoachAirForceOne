"""
Feedback/Learning Collector.
Simulates fetching thread.closed events and outcome data.
"""

from __future__ import annotations

import random
import time
import uuid
from typing import Generator, Tuple, Dict, Any, List

from kernel.models import ThreadClosedEvent, ThreadState


class FeedbackCollector:
    """
    Simulates collection of thread.closed events and outcome data.
    In production, this would subscribe to the event bus and call external APIs.
    """

    def __init__(self, batch_size: int = 10):
        self.batch_size = batch_size
        self._counter = 0

    def fetch_batch(self) -> List[Tuple[ThreadClosedEvent, Dict[str, Any]]]:
        """
        Generate a batch of (thread_closed_event, outcome_data) tuples.
        Outcome data simulates C2ISR/Debrief and LMS data.
        """
        batch: List[Tuple[ThreadClosedEvent, Dict[str, Any]]] = []
        for _ in range(self.batch_size):
            self._counter += 1
            thread_id = f"thread-{self._counter:06d}"
            prospect_id = f"prospect-{random.randint(1, 100):03d}"
            trainee_id = f"trainee-{random.randint(1, 50):02d}"
            # Simulate thread closed event
            thread_closed = ThreadClosedEvent(
                thread_id=thread_id,
                prospect_id=prospect_id,
                trainee_id=trainee_id,
                actions=[{"action": "action1"}, {"action": "action2"}],
                qa_pairs=[{"question": "q1", "answer": "a1"}],
                final_state=ThreadState.COMPLETED,
                timestamp=int(time.time() * 1000),
            )
            # Simulate outcome data
            outcome = {
                "trainee_id": trainee_id,
                "sortie_score": random.uniform(60, 100),
                "safety_events": random.randint(0, 3),
                "instructor_rating": random.uniform(1, 5),
                "self_assessment": random.uniform(1, 5),
                "timestamp": int(time.time() * 1000) - random.randint(0, 3600000),  # within last hour
            }
            batch.append((thread_closed, outcome))
        return batch

    def start_stream(self, duration_seconds: float = 10.0) -> Generator[Tuple[ThreadClosedEvent, Dict[str, Any]], None, None]:
        """
        Yield items for the given duration.
        """
        end_time = time.time() + duration_seconds
        while time.time() < end_time:
            batch = self.fetch_batch()
            for item in batch:
                yield item
            time.sleep(0.5)  # simulate interval between batches