"""Governance Fetcher - Consumes validation targets from event bus."""

from __future__ import annotations

import random
import threading
import time
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from collections import deque

from kernel.models import (
    OutreachDraft,
    ReviewDecision,
    ReviewAction,
    ConversationThread,
    ThreadState,
)
from kernel.event_bus import EventBus, EventTopics


class TargetType(str, Enum):
    """Type of validation target."""
    OUTREACH_DRAFT = "OUTREACH_DRAFT"
    REVIEW_EDIT = "REVIEW_EDIT"
    CONVERSATION_DELIVERY = "CONVERSATION_DELIVERY"


@dataclass
class ValidationTarget:
    """A content item that needs governance validation."""
    target_id: str
    target_type: TargetType
    content: str
    metadata: Dict[str, Any]
    source_event: Dict[str, Any]
    received_at: int


class GovernanceFetcher:
    """
    Fetches validation targets from the event bus.
    
    Subscribes to:
    - coach.outreach.draft (OutreachDraft)
    - coach.review.decision (ReviewDecision with action=EDIT)
    - coach.conversation.delivery (ConversationThread with final content)
    
    Provides a thread-safe queue for the harness to process.
    """

    def __init__(
        self,
        event_bus: Optional[EventBus] = None,
        subscriber_id: str = "governance-fetcher",
        max_queue_size: int = 1000,
    ):
        self._event_bus = event_bus or EventBus()
        self._subscriber_id = subscriber_id
        self._queue: deque = deque(maxlen=max_queue_size)
        self._lock = threading.RLock()
        self._subscriptions: List[str] = []
        self._running = False
        self._stats = {
            "outreach_drafts": 0,
            "review_edits": 0,
            "conversation_deliveries": 0,
            "total_received": 0,
        }

    def start(self) -> None:
        """Subscribe to event bus topics and begin receiving events."""
        with self._lock:
            if self._running:
                return
            self._running = True

        # Subscribe to outreach drafts
        sub_id = self._event_bus.subscribe(
            topic=EventTopics.OUTREACH_DRAFT,
            subscriber_id=f"{self._subscriber_id}-outreach",
            handler=self._handle_outreach_draft,
        )
        self._subscriptions.append(sub_id)

        # Subscribe to review decisions (filter for EDIT actions)
        sub_id = self._event_bus.subscribe(
            topic=EventTopics.REVIEW_DECISION,
            subscriber_id=f"{self._subscriber_id}-review",
            handler=self._handle_review_decision,
            filter={"action": ReviewAction.EDIT.value},
        )
        self._subscriptions.append(sub_id)

        # Subscribe to conversation deliveries
        sub_id = self._event_bus.subscribe(
            topic=EventTopics.CONVERSATION_UPDATE,
            subscriber_id=f"{self._subscriber_id}-conversation",
            handler=self._handle_conversation_delivery,
            filter={"state": ThreadState.DELIVERED.value},
        )
        self._subscriptions.append(sub_id)

    def stop(self) -> None:
        """Unsubscribe from all topics."""
        with self._lock:
            if not self._running:
                return
            self._running = False

        for sub_id in self._subscriptions:
            self._event_bus.unsubscribe(sub_id)
        self._subscriptions.clear()

    def _handle_outreach_draft(self, payload: Dict[str, Any]) -> None:
        """Process an outreach draft event."""
        try:
            draft = OutreachDraft(**payload)
            content = self._extract_content_from_draft(draft)
            
            target = ValidationTarget(
                target_id=draft.draft_id,
                target_type=TargetType.OUTREACH_DRAFT,
                content=content,
                metadata={
                    "prospect_id": draft.prospect_id,
                    "modality": draft.modality.value,
                    "confidence": draft.confidence,
                    "evidence_refs": draft.evidence_refs,
                },
                source_event=payload,
                received_at=int(time.time() * 1000),
            )
            
            with self._lock:
                self._queue.append(target)
                self._stats["outreach_drafts"] += 1
                self._stats["total_received"] += 1
        except Exception as e:
            # Log but don't crash the handler
            print(f"[GovernanceFetcher] Error processing outreach draft: {e}")

    def _handle_review_decision(self, payload: Dict[str, Any]) -> None:
        """Process a review decision (EDIT) event."""
        try:
            decision = ReviewDecision(**payload)
            if decision.action != ReviewAction.EDIT:
                return
            
            if not decision.modified_content:
                return
                
            content = self._extract_content_from_draft(decision.modified_content)
            
            target = ValidationTarget(
                target_id=decision.decision_id,
                target_type=TargetType.REVIEW_EDIT,
                content=content,
                metadata={
                    "original_draft_id": decision.draft_id,
                    "reviewer_id": decision.reviewer_id,
                    "role": decision.role.value,
                    "rationale": decision.rationale,
                },
                source_event=payload,
                received_at=int(time.time() * 1000),
            )
            
            with self._lock:
                self._queue.append(target)
                self._stats["review_edits"] += 1
                self._stats["total_received"] += 1
        except Exception as e:
            print(f"[GovernanceFetcher] Error processing review decision: {e}")

    def _handle_conversation_delivery(self, payload: Dict[str, Any]) -> None:
        """Process a conversation delivery event."""
        try:
            thread = ConversationThread(**payload)
            # Only validate when thread reaches DELIVERED state with final content
            if thread.state != ThreadState.DELIVERED:
                return
            
            # Extract the final delivered content
            content = self._extract_content_from_thread(thread)
            if not content:
                return
                
            target = ValidationTarget(
                target_id=thread.thread_id,
                target_type=TargetType.CONVERSATION_DELIVERY,
                content=content,
                metadata={
                    "prospect_id": thread.prospect_id,
                    "trainee_id": thread.trainee_id,
                    "ip_id": thread.ip_id,
                    "draft_id": thread.draft_id,
                    "actions": thread.actions,
                    "qa_pairs": thread.qa_pairs,
                },
                source_event=payload,
                received_at=int(time.time() * 1000),
            )
            
            with self._lock:
                self._queue.append(target)
                self._stats["conversation_deliveries"] += 1
                self._stats["total_received"] += 1
        except Exception as e:
            print(f"[GovernanceFetcher] Error processing conversation delivery: {e}")

    def _extract_content_from_draft(self, draft: OutreachDraft) -> str:
        """Extract text content from an outreach draft based on modality."""
        content = draft.content
        if isinstance(content, dict):
            # Different modalities have different content structures
            if "text" in content:
                return content["text"]
            elif "steps" in content:
                return " ".join(step.get("description", "") for step in content["steps"])
            elif "items" in content:
                return " ".join(item.get("text", "") for item in content["items"])
            elif "script" in content:
                return content["script"]
        return str(content)

    def _extract_content_from_thread(self, thread: ConversationThread) -> str:
        """Extract final delivered content from a conversation thread."""
        # Combine the original draft content with any subsequent messages
        # For now, return a representation of the thread's final state
        parts = []
        if thread.actions:
            for action in thread.actions:
                if isinstance(action, dict) and "content" in action:
                    parts.append(str(action["content"]))
        if thread.qa_pairs:
            for qa in thread.qa_pairs:
                if isinstance(qa, dict):
                    parts.append(str(qa.get("answer", "")))
        return " ".join(parts) if parts else ""

    def fetch_batch(self, batch_size: int = 10) -> List[ValidationTarget]:
        """
        Fetch a batch of validation targets from the queue.
        
        Args:
            batch_size: Maximum number of targets to return
            
        Returns:
            List of ValidationTarget objects (up to batch_size)
        """
        with self._lock:
            batch = []
            for _ in range(min(batch_size, len(self._queue))):
                if self._queue:
                    batch.append(self._queue.popleft())
            return batch

    def get_stats(self) -> Dict[str, int]:
        """Get fetcher statistics."""
        with self._lock:
            return self._stats.copy()

    def queue_size(self) -> int:
        """Get current queue size."""
        with self._lock:
            return len(self._queue)

    def is_running(self) -> bool:
        """Check if fetcher is running."""
        with self._lock:
            return self._running

    def __enter__(self) -> "GovernanceFetcher":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()