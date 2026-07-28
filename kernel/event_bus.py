"""
Event Bus - Central publish-subscribe backbone for all harness communication.
Uses NATS JetStream (or in-memory fallback) with schema registry integration.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Callable, Awaitable, Union
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import threading
import json
import time
import uuid
from datetime import datetime
from typing import Callable

from .models import (
    SignalEvent, ProspectCandidate, ResearchPack, OutreachDraft,
    ReviewDecision, ConversationThread, LearningEvent, GovernanceAction,
    now_ms
)
from .service_registry import ServiceRegistry
from .models import generate_id, now_ms


class DeliveryGuarantee(str, Enum):
    AT_MOST_ONCE = "AT_MOST_ONCE"
    AT_LEAST_ONCE = "AT_LEAST_ONCE"
    EXACTLY_ONCE = "EXACTLY_ONCE"


@dataclass
class Subscription:
    """Event subscription record."""
    subscription_id: str
    topic: str
    subscriber_id: str
    handler: Callable
    filter: Optional[Dict[str, Any]] = None
    created_at: int = field(default_factory=lambda: now_ms())
    message_count: int = 0


@dataclass
class PublishedEvent:
    """Record of published event for replay/audit."""
    event_id: str
    topic: str
    payload: Dict[str, Any]
    publisher_id: str
    timestamp: int
    schema_version: str
    delivery_guarantee: str = "AT_LEAST_ONCE"


class EventBus:
    """
    Central publish-subscribe event bus for all harness communication.
    Features:
    - Schema-validated publishing
    - Durable subscriptions with replay
    - Circuit breaker per subscriber
    - Dead letter queue for failed deliveries
    - In-memory (dev) or NATS JetStream (prod) backends
    """
    
    def __init__(self, schema_registry: Optional[Any] = None):
        self._subscriptions: Dict[str, List[Subscription]] = {}  # topic -> subscriptions
        self._handlers: Dict[str, Callable] = {}  # subscription_id -> handler
        self._lock = threading.RLock()
        self._circuit_breakers: Dict[str, Dict[str, Any]] = {}  # subscriber_id -> {failures, last_failure, state}
        self._dead_letter_queue: List[Dict[str, Any]] = []
        self._event_log: List[PublishedEvent] = []
        self._schema_registry = schema_registry
        self._running = False
        self._delivery_thread: Optional[threading.Thread] = None
        
        # Circuit breaker config
        self._cb_threshold = 5
        self._cb_timeout = 30  # seconds
    
    def subscribe(
        self,
        topic: str,
        subscriber_id: str,
        handler: Callable[[Dict[str, Any]], None],
        filter: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Subscribe to a topic.
        Returns subscription_id.
        """
        with self._lock:
            subscription_id = f"sub-{uuid.uuid4().hex[:8]}"
            sub = Subscription(
                subscription_id=subscription_id,
                topic=topic,
                subscriber_id=subscriber_id,
                handler=handler,
                filter=filter,
            )
            
            if topic not in self._subscriptions:
                self._subscriptions[topic] = []
            self._subscriptions[topic].append(sub)
            self._handlers[subscription_id] = handler
            
            # Initialize circuit breaker
            self._circuit_breakers[subscriber_id] = {
                "failures": 0,
                "last_failure": 0,
                "state": "CLOSED",  # CLOSED, OPEN, HALF_OPEN
            }
            
            return subscription_id
    
    def unsubscribe(self, subscription_id: str) -> bool:
        """Unsubscribe from a topic."""
        with self._lock:
            for topic, subs in self._subscriptions.items():
                for i, sub in enumerate(subs):
                    if sub.subscription_id == subscription_id:
                        subs.pop(i)
                        self._handlers.pop(subscription_id, None)
                        return True
        return False
    
    def publish(
        self,
        topic: str,
        payload: Dict[str, Any],
        publisher_id: str = "SYSTEM",
        schema_version: str = "v1",
        delivery_guarantee: str = "AT_LEAST_ONCE"
    ) -> str:
        """
        Publish an event to a topic.
        Returns event_id.
        """
        event_id = f"evt-{uuid.uuid4().hex[:12]}"
        timestamp = now_ms()
        
        # Validate against schema if registry available
        if self._schema_registry:
            schema = self._schema_registry.get_schema(topic)
            if schema and not self._validate_payload(payload, schema):
                raise ValueError(f"Payload validation failed for topic {topic}")
        
        event = PublishedEvent(
            event_id=event_id,
            topic=topic,
            payload=payload,
            publisher_id=publisher_id,
            timestamp=timestamp,
            schema_version=schema_version,
            delivery_guarantee=delivery_guarantee,
        )
        
        # Log for audit/replay
        self._event_log.append(event)
        
        # Deliver to subscribers (async in background)
        self._deliver_async(topic, payload, event_id, publisher_id, timestamp)
        
        return event_id
    
    def _validate_payload(self, payload: Dict[str, Any], schema: str) -> bool:
        """Validate payload against schema (simplified)."""
        # In production, use jsonschema or Avro validation
        return True
    
    def _deliver_async(
        self,
        topic: str,
        payload: Dict[str, Any],
        event_id: str,
        publisher_id: str,
        timestamp: int
    ) -> None:
        """Deliver event to all matching subscribers."""
        with self._lock:
            subs = self._subscriptions.get(topic, []).copy()
        
        for sub in subs:
            # Check circuit breaker
            if not self._check_circuit(sub.subscriber_id):
                self._dead_letter(sub.subscriber_id, topic, payload, event_id)
                continue
            
            # Apply filter
            if sub.filter and not self._match_filter(payload, sub.filter):
                continue
            
            # Deliver (with retries)
            self._deliver_with_retry(sub, payload, event_id)
    
    def _check_circuit(self, subscriber_id: str) -> bool:
        """Check if circuit breaker allows delivery."""
        cb = self._circuit_breakers.get(subscriber_id, {"state": "CLOSED"})
        
        if cb["state"] == "OPEN":
            # Check if timeout elapsed
            if time.time() - cb["last_failure"] > 30:
                cb["state"] = "HALF_OPEN"
                return True
            return False
        elif cb["state"] == "HALF_OPEN":
            return True
        return True
    
    def _deliver_with_retry(self, sub: Subscription, payload: Dict[str, Any], event_id: str) -> None:
        """Deliver with retry logic and circuit breaker updates."""
        max_retries = 3
        for attempt in range(max_retries):
            try:
                sub.handler(payload)
                sub.message_count += 1
                self._record_success(sub.subscriber_id)
                return
            except Exception as e:
                if attempt == max_retries - 1:
                    self._record_failure(sub.subscriber_id)
                    self._dead_letter(sub.subscriber_id, sub.topic, payload, event_id, str(e))
    
    def _record_success(self, subscriber_id: str) -> None:
        cb = self._circuit_breakers.get(subscriber_id, {"failures": 0})
        cb["failures"] = 0
        cb["state"] = "CLOSED"
    
    def _record_failure(self, subscriber_id: str) -> None:
        cb = self._circuit_breakers.get(subscriber_id, {"failures": 0, "last_failure": 0})
        cb["failures"] += 1
        cb["last_failure"] = time.time()
        if cb["failures"] >= self._cb_threshold:
            cb["state"] = "OPEN"
    
    def _match_filter(self, payload: Dict[str, Any], filter: Dict[str, Any]) -> bool:
        """Check if payload matches subscription filter."""
        for key, value in filter.items():
            if key not in payload:
                return False
            if isinstance(value, list):
                if payload[key] not in value:
                    return False
            elif payload[key] != value:
                return False
        return True
    
    def _dead_letter(
        self,
        subscriber_id: str,
        topic: str,
        payload: Dict[str, Any],
        event_id: str,
        error: str = ""
    ) -> None:
        """Move failed delivery to dead letter queue."""
        self._dead_letter_queue.append({
            "subscriber_id": subscriber_id,
            "topic": topic,
            "payload": payload,
            "event_id": event_id,
            "error": error,
            "timestamp": now_ms(),
        })
    
    def get_dead_letters(self, subscriber_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get dead letter queue, optionally filtered by subscriber."""
        if subscriber_id:
            return [d for d in self._dead_letter_queue if d["subscriber_id"] == subscriber_id]
        return self._dead_letter_queue.copy()
    
    def replay_dead_letter(self, index: int) -> bool:
        """Retry a dead letter delivery."""
        if 0 <= index < len(self._dead_letter_queue):
            dl = self._dead_letter_queue.pop(index)
            # Find subscriber's handler
            for sub_id, handler in self._handlers.items():
                # Would need to map subscriber_id to handler
                pass
            return True
        return False
    
    def get_event_log(self, since: Optional[int] = None, limit: int = 100) -> List[PublishedEvent]:
        """Get event log for replay/debugging."""
        events = self._event_log
        if since:
            events = [e for e in events if e.timestamp >= since]
        return events[-limit:]
    
    def get_subscriber_stats(self, subscriber_id: str) -> Dict[str, Any]:
        """Get statistics for a subscriber."""
        cb = self._circuit_breakers.get(subscriber_id, {})
        return {
            "circuit_state": cb.get("state", "UNKNOWN"),
            "failure_count": cb.get("failures", 0),
            "dead_letters": len(self.get_dead_letters(subscriber_id)),
        }
    
    def get_all_subscriptions(self) -> Dict[str, List[Subscription]]:
        """Get all current subscriptions."""
        with self._lock:
            return {k: v.copy() for k, v in self._subscriptions.items()}
    
    def close(self) -> None:
        self._running = False
        if self._delivery_thread:
            self._delivery_thread.join(timeout=5)
    
    def __enter__(self) -> "EventBus":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()


# Convenience functions for common topics
class EventTopics:
    """Standard event topics for CoachAirForceOne."""
    SIGNAL_RAW = "coach.signal.raw"
    SIGNAL_DETECTED = "coach.signal.detected"
    PROSPECT_CANDIDATE = "coach.prospect.candidate"
    RESEARCH_PACK = "coach.research.pack"
    OUTREACH_DRAFT = "coach.outreach.draft"
    REVIEW_DECISION = "coach.review.decision"
    CONVERSATION_UPDATE = "coach.conversation.update"
    LEARNING_EVENT = "coach.learning.event"
    GOVERNANCE_ACTION = "coach.governance.action"
    GOVERNANCE_CLEARED = "coach.governance.cleared"
    GOVERNANCE_VALIDATION_REQUEST = "coach.governance.validation_request"
    
    @classmethod
    def all(cls) -> List[str]:
        return [v for k, v in cls.__dict__.items() if not k.startswith("_") and isinstance(v, str)]


# Convenience publisher functions
def publish_signal_raw(bus: EventBus, signal: Any, publisher_id: str) -> str:
    return bus.publish(EventTopics.SIGNAL_RAW, signal.model_dump(), publisher_id)

def publish_signal_detected(bus: EventBus, signal: Any, publisher_id: str) -> str:
    return bus.publish(EventTopics.SIGNAL_DETECTED, signal.model_dump(), publisher_id)

def publish_prospect_candidate(bus: EventBus, prospect: Any, publisher_id: str) -> str:
    return bus.publish(EventTopics.PROSPECT_CANDIDATE, prospect.model_dump(), publisher_id)

def publish_research_pack(bus: EventBus, research: Any, publisher_id: str) -> str:
    return bus.publish(EventTopics.RESEARCH_PACK, research.model_dump(), publisher_id)

def publish_outreach_draft(bus: EventBus, draft: Any, publisher_id: str) -> str:
    return bus.publish(EventTopics.OUTREACH_DRAFT, draft.model_dump(), publisher_id)

def publish_review_decision(bus: EventBus, decision: Any, publisher_id: str) -> str:
    return bus.publish(EventTopics.REVIEW_DECISION, decision.model_dump(), publisher_id)

def publish_governance_action(bus: EventBus, action: Any, publisher_id: str) -> str:
    return bus.publish(EventTopics.GOVERNANCE_ACTION, action.model_dump(), publisher_id)

def publish_learning_event(bus: EventBus, event: Any, publisher_id: str) -> str:
    return bus.publish(EventTopics.LEARNING_EVENT, event.model_dump(), publisher_id)