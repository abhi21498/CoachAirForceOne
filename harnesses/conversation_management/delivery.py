"""
Delivery Manager for Conversation Management Harness.
Simulates delivering coaching content to trainee via Debrief System, LMS, or Email.
"""

from __future__ import annotations

import time
import random
from typing import Dict, Any, Optional

from kernel.models import ConversationThread, ThreadState

class DeliveryManager:
    """
    Handles delivery of outreach drafts to the trainee.
    In a real system, this would call external services (Debrief System, LMS, Email).
    For simulation, we'll just log and return a success/failure based on probability.
    """

    def __init__(self, success_probability: float = 0.95):
        """
        Initialize the delivery manager.

        Args:
            success_probability: Probability that a delivery attempt succeeds (0.0 to 1.0).
        """
        if not 0 <= success_probability <= 1:
            raise ValueError("success_probability must be between 0 and 1")
        self.success_probability = success_probability
        self._stats = {
            "attempts": 0,
            "successes": 0,
            "failures": 0,
        }

    def deliver(
        self,
        thread: ConversationThread,
        channel: str = "DEBRIEF_SYSTEM",
        max_retries: int = 3,
    ) -> tuple[bool, Optional[Dict[str, Any]]]:
        """
        Attempt to deliver the outreach draft to the trainee.

        Args:
            thread: The conversation thread containing the draft to deliver.
            channel: The delivery channel to use (DEBRIEF_SYSTEM, LMS, EMAIL).
            max_retries: Maximum number of retry attempts.

        Returns:
            A tuple (success, receipt) where:
                success: True if delivery succeeded, False otherwise.
                receipt: A dictionary with delivery details if successful, None otherwise.
        """
        attempt = 0
        delay = 1  # initial delay in seconds (we'll simulate waiting)
        while attempt <= max_retries:
            attempt += 1
            self._stats["attempts"] += 1

            # Simulate network delay
            time.sleep(0.01 * attempt)  # 10ms, 20ms, etc.

            # Determine if this attempt succeeds
            if random.random() < self.success_probability:
                self._stats["successes"] += 1
                # Generate a delivery receipt
                receipt = {
                    "delivery_id": f"delivery-{attempt}-{int(time.time()*1000)}",
                    "channel": channel,
                    "timestamp": int(time.time() * 1000),
                    "delivery_receipt": f"Message delivered via {channel} at {time.time()}",
                }
                return True, receipt
            else:
                self._stats["failures"] += 1
                if attempt < max_retries:
                    # Wait before retry (exponential backoff)
                    time.sleep(delay)
                    delay *= 2
                else:
                    # Max retries exceeded
                    break

        # If we get here, all attempts failed
        return None, None

    def get_stats(self) -> Dict[str, Any]:
        """Get delivery statistics."""
        return self._stats.copy()


# Example usage and simple test
if __name__ == "__main__":
    # We need a sample thread to test
    from harnesses.conversation_management.fetcher import ConversationFetcher
    from harnesses.conversation_management.factory import ThreadFactory
    from kernel.models import OutreachDraft, ReviewDecision, Modality, ReviewAction, ReviewRole, ThreadState, generate_id, now_ms

    # Create a mock draft and decision
    draft = OutreachDraft(
        draft_id=f"draft-{generate_id()[:8]}",
        prospect_id=f"prospect-{generate_id()[:8]}",
        modality=Modality.TEXT,
        content={"text": "Sample feedback"},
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
    # Create a thread
    factory = ThreadFactory()
    thread = factory.create_thread(decision, draft)
    # Set state to PENDING_DELIVERY for testing
    thread.state = ThreadState.PENDING_DELIVERY

    # Test delivery
    dm = DeliveryManager(success_probability=0.9)
    print(f"Attempting delivery for thread {thread.thread_id}...")
    success, receipt = dm.deliver(thread, channel="DEBRIEF_SYSTEM", max_retries=2)
    if success:
        print(f"Delivery succeeded! Receipt: {receipt}")
    else:
        print("Delivery failed after all retries.")
    print(f"Delivery stats: {dm.get_stats()}")