"""
Integration Module - Wires all harnesses to the shared Kernel Event Bus and Service Registry.
"""

from __future__ import annotations

import logging
from typing import Dict, Any, List

from kernel.event_bus import EventBus, EventTopics
from kernel.service_registry import ServiceRegistry
from kernel.models import OutreachDraft

# Import all harnesses and their components
from harnesses.signal_monitor.harness import SignalMonitorHarness
from harnesses.signal_monitor.fetcher import SignalFetcher
from harnesses.signal_monitor.filter import SignalFilter
from harnesses.signal_monitor.scorer import SignalScorer
from harnesses.signal_monitor.publisher import SignalPublisher

from harnesses.prospect_identification.harness import ProspectorHarness
from harnesses.prospect_identification.fetcher import SignalEventFetcher
from harnesses.prospect_identification.scorer import ProspectorScorer
from harnesses.prospect_identification.publisher import ProspectorPublisher

from harnesses.research.harness import ResearchHarness
from harnesses.research.fetcher import ResearchFetcher
from harnesses.research.processor import ResearchProcessor
from harnesses.research.publisher import ResearchPublisher

from harnesses.outreach_generation.harness import OutreachHarness
from harnesses.outreach_generation.fetcher import OutreachFetcher
from harnesses.outreach_generation.modality_selector import ModalitySelector
from harnesses.outreach_generation.prompt_renderer import PromptRenderer
from harnesses.outreach_generation.llm_generator import LLMGenerator
from harnesses.outreach_generation.post_processor import OutreachPostProcessor
from harnesses.outreach_generation.publisher import OutreachPublisher
from harnesses.human_review.harness import HumanReviewHarness
from harnesses.human_review.fetcher import HumanReviewFetcher
from harnesses.human_review.reviewer import HumanReviewReviewer
from harnesses.human_review.governor import HumanReviewGovernanceValidator as ReviewGovernor
from harnesses.human_review.publisher import HumanReviewPublisher as OutreachDraftPublisher

from harnesses.conversation_management.harness import ConversationHarness
from harnesses.conversation_management.fetcher import ConversationFetcher
from harnesses.conversation_management.factory import ThreadFactory
from harnesses.conversation_management.delivery import DeliveryManager
from harnesses.conversation_management.actionmanager import ActionManager
from harnesses.conversation_management.qamanager import QAManager
from harnesses.conversation_management.publisher import ConversationPublisher

from harnesses.feedback_learning.harness import FeedbackLearningHarness
from harnesses.feedback_learning.collector import FeedbackCollector
from harnesses.feedback_learning.reward import RewardCalculator
from harnesses.feedback_learning.aggregator import Aggregator
from harnesses.feedback_learning.trigger import TriggerEvaluator
from harnesses.feedback_learning.publisher import LearningEventPublisher

from harnesses.governance.harness import GovernanceHarness
from harnesses.governance.fetcher import GovernanceFetcher
from harnesses.governance.engine import PolicyEngine
from harnesses.governance.publisher import GovernancePublisher

logger = logging.getLogger(__name__)

# Event-driven fetcher classes (to replace standard fetchers with event-driven versions)
class EventDrivenSignalEventFetcher:
    """Event-driven fetcher that subscribes to SIGNAL_DETECTED topic and yields SignalEvents."""
    def __init__(self, event_bus: EventBus):
        self._event_bus = event_bus
        self._events = []
        self._lock = __import__('threading').Lock()
        self._condition = __import__('threading').Condition(self._lock)
        self._subscription_id = None
        self._running = False

    def start(self) -> None:
        import threading
        from kernel.models import SignalEvent
        with self._lock:
            if self._running:
                return
            self._running = True
        def handler(event_data):
            try:
                signal_event = SignalEvent.model_validate(event_data)
                with self._lock:
                    self._events.append(signal_event)
                    self._condition.notify_all()
            except Exception as e:
                logger.error(f"Error processing SignalEvent: {e}")
        self._subscription_id = self._event_bus.subscribe(
            topic=EventTopics.SIGNAL_RAW,
            subscriber_id="prospect_identification_fetcher",
            handler=handler
        )
        logger.debug(f"EventDrivenSignalEventFetcher started, subscribed to {EventTopics.SIGNAL_RAW}")

    def stop(self) -> None:
        if self._subscription_id:
            self._event_bus.unsubscribe(self._subscription_id)
            self._subscription_id = None
        self._running = False
        with self._lock:
            self._condition.notify_all()

    def fetch_signal_events(self, duration_seconds: int = 10):
        import time
        end_time = time.time() + duration_seconds
        while time.time() < end_time:
            with self._lock:
                remaining = end_time - time.time()
                if remaining <= 0:
                    break
                if not self._events:
                    self._condition.wait(timeout=min(0.1, remaining))
                    continue
                while self._events:
                    yield self._events.pop(0)

    def is_running(self) -> bool:
        return self._running

class EventDrivenProspectorFetcher:
    """Event-driven fetcher that subscribes to PROSPECT_CANDIDATE topic and yields ProspectCandidates."""
    def __init__(self, event_bus: EventBus):
        self._event_bus = event_bus
        self._prospects = []
        self._lock = __import__('threading').Lock()
        self._condition = __import__('threading').Condition(self._lock)
        self._subscription_id = None
        self._running = False

    def start(self) -> None:
        import threading
        from kernel.models import ProspectCandidate
        with self._lock:
            if self._running:
                return
            self._running = True
        def handler(event_data):
            try:
                prospect = ProspectCandidate.model_validate(event_data)
                with self._lock:
                    self._prospects.append(prospect)
                    self._condition.notify_all()
            except Exception as e:
                logger.error(f"Error processing ProspectCandidate: {e}")
        self._subscription_id = self._event_bus.subscribe(
            topic=EventTopics.PROSPECT_CANDIDATE,
            subscriber_id="research_fetcher",
            handler=handler
        )
        logger.debug(f"EventDrivenProspectorFetcher started, subscribed to {EventTopics.PROSPECT_CANDIDATE}")

    def stop(self) -> None:
        if self._subscription_id:
            self._event_bus.unsubscribe(self._subscription_id)
            self._subscription_id = None
        self._running = False
        with self._lock:
            self._condition.notify_all()

    def fetch_prospects(self, duration_seconds: int = 10):
        import time
        end_time = time.time() + duration_seconds
        while time.time() < end_time:
            with self._lock:
                remaining = end_time - time.time()
                if remaining <= 0:
                    break
                if not self._prospects:
                    self._condition.wait(timeout=min(0.1, remaining))
                    continue
                while self._prospects:
                    yield self._prospects.pop(0)

    def fetch_batch(self, batch_size: int = 100):
        import time
        prospects = []
        deadline = time.time() + 1.0
        while len(prospects) < batch_size and time.time() < deadline:
            with self._lock:
                if not self._prospects:
                    self._condition.wait(timeout=min(0.1, deadline - time.time()))
                    continue
                while self._prospects and len(prospects) < batch_size:
                    prospect = self._prospects.pop(0)
                    prospects.append(prospect)
        return prospects

    def is_running(self) -> bool:
        return self._running

class EventDrivenResearchFetcher:
    """Event-driven fetcher that subscribes to PROSPECT_CANDIDATE and RESEARCH_PACK topics and yields (ProspectCandidate, ResearchPack) pairs."""
    def __init__(self, event_bus: EventBus):
        self._event_bus = event_bus
        self._prospects = {}  # prospect_id -> ProspectCandidate
        self._research_packs = {}  # prospect_id -> ResearchPack
        self._pairs = []  # List of (ProspectCandidate, ResearchPack) pairs ready to yield
        self._lock = __import__('threading').Lock()
        self._condition = __import__('threading').Condition(self._lock)
        self._sub_prospect_id = None
        self._sub_research_id = None
        self._running = False

    def start(self) -> None:
        import threading
        from kernel.models import ProspectCandidate, ResearchPack
        with self._lock:
            if self._running:
                return
            self._running = True
        
        def prospect_handler(event_data):
            try:
                prospect = ProspectCandidate.model_validate(event_data)
                with self._lock:
                    self._prospects[prospect.prospect_id] = prospect
                    # Check if we have a matching research pack
                    if prospect.prospect_id in self._research_packs:
                        research_pack = self._research_packs.pop(prospect.prospect_id)
                        self._pairs.append((prospect, research_pack))
                        self._condition.notify_all()
            except Exception as e:
                logger.error(f"Error processing ProspectCandidate: {e}")
        
        def research_handler(event_data):
            try:
                research_pack = ResearchPack.model_validate(event_data)
                with self._lock:
                    self._research_packs[research_pack.prospect_id] = research_pack
                    # Check if we have a matching prospect
                    if research_pack.prospect_id in self._prospects:
                        prospect = self._prospects.pop(research_pack.prospect_id)
                        self._pairs.append((prospect, research_pack))
                        self._condition.notify_all()
            except Exception as e:
                logger.error(f"Error processing ResearchPack: {e}")
        
        self._sub_prospect_id = self._event_bus.subscribe(
            topic=EventTopics.PROSPECT_CANDIDATE,
            subscriber_id="outreach_generation_fetcher_prospect",
            handler=prospect_handler
        )
        self._sub_research_id = self._event_bus.subscribe(
            topic=EventTopics.RESEARCH_PACK,
            subscriber_id="outreach_generation_fetcher_research",
            handler=research_handler
        )
        logger.debug("EventDrivenResearchFetcher started, subscribed to PROSPECT_CANDIDATE and RESEARCH_PACK")

    def stop(self) -> None:
        if self._sub_prospect_id:
            self._event_bus.unsubscribe(self._sub_prospect_id)
            self._sub_prospect_id = None
        if self._sub_research_id:
            self._event_bus.unsubscribe(self._sub_research_id)
            self._sub_research_id = None
        self._running = False
        with self._lock:
            self._condition.notify_all()

    def fetch_pairs(self, duration_seconds: int = 10):
        import time
        end_time = time.time() + duration_seconds
        while time.time() < end_time:
            with self._lock:
                remaining = end_time - time.time()
                if remaining <= 0:
                    break
                if not self._pairs:
                    self._condition.wait(timeout=min(0.1, remaining))
                    continue
                while self._pairs:
                    yield self._pairs.pop(0)

    def fetch_batch(self, batch_size: int = 100):
        import time
        pairs = []
        deadline = time.time() + 1.0
        while len(pairs) < batch_size and time.time() < deadline:
            with self._lock:
                if not self._pairs:
                    self._condition.wait(timeout=min(0.1, deadline - time.time()))
                    continue
                while self._pairs and len(pairs) < batch_size:
                    pair = self._pairs.pop(0)
                    pairs.append(pair)
        return pairs

    def is_running(self) -> bool:
        return self._running

class EventDrivenOutreachFetcher:
    """Event-driven fetcher that subscribes to OUTREACH_DRAFT topic and yields OutreachDrafts."""
    def __init__(self, event_bus: EventBus):
        self._event_bus = event_bus
        self._outreach_drafts = []
        self._lock = __import__('threading').Lock()
        self._condition = __import__('threading').Condition(self._lock)
        self._subscription_id = None
        self._running = False

    def start(self) -> None:
        import threading
        from kernel.models import OutreachDraft
        with self._lock:
            if self._running:
                return
            self._running = True
        def handler(event_data):
            try:
                outreach_draft = OutreachDraft.model_validate(event_data)
                with self._lock:
                    self._outreach_drafts.append(outreach_draft)
                    self._condition.notify_all()
            except Exception as e:
                logger.error(f"Error processing OutreachDraft: {e}")
        self._subscription_id = self._event_bus.subscribe(
            topic=EventTopics.OUTREACH_DRAFT,
            subscriber_id="human_review_fetcher",
            handler=handler
        )
        logger.debug(f"EventDrivenOutreachFetcher started, subscribed to {EventTopics.OUTREACH_DRAFT}")

    def stop(self) -> None:
        if self._subscription_id:
            self._event_bus.unsubscribe(self._subscription_id)
            self._subscription_id = None
        self._running = False
        with self._lock:
            self._condition.notify_all()

    def fetch_drafts(self, duration_seconds: int = 10):
        import time
        end_time = time.time() + duration_seconds
        while time.time() < end_time:
            with self._lock:
                remaining = end_time - time.time()
                if remaining <= 0:
                    break
                if not self._outreach_drafts:
                    self._condition.wait(timeout=min(0.1, remaining))
                    continue
                while self._outreach_drafts:
                    yield self._outreach_drafts.pop(0)

    def fetch_batch(self, batch_size: int = 100):
        import time
        outreach_drafts = []
        deadline = time.time() + 1.0
        while len(outreach_drafts) < batch_size and time.time() < deadline:
            with self._lock:
                if not self._outreach_drafts:
                    self._condition.wait(timeout=min(0.1, deadline - time.time()))
                    continue
                while self._outreach_drafts and len(outreach_drafts) < batch_size:
                    draft = self._outreach_drafts.pop(0)
                    outreach_drafts.append(draft)
        return outreach_drafts

    def is_running(self) -> bool:
        return self._running

class EventDrivenReviewFetcher:
    """Event-driven fetcher that subscribes to REVIEW_DECISION topic and yields (ReviewDecision, OutreachDraft) pairs (APPROVE only)."""
    def __init__(self, event_bus: EventBus, draft_cache: dict, lock):
        self._event_bus = event_bus
        self._decisions = []
        self._lock = lock  # Use the integration's lock
        self._condition = __import__('threading').Condition(lock)
        self._subscription_id = None
        self._running = False
        self._draft_cache = draft_cache

    def start(self) -> None:
        import threading
        from kernel.models import ReviewDecision, ReviewAction
        with self._lock:
            if self._running:
                return
            self._running = True
        def handler(event_data):
            try:
                decision = ReviewDecision.model_validate(event_data)
                if decision.action == ReviewAction.APPROVE:
                    with self._lock:
                        # Get the associated draft from cache
                        draft = self._draft_cache.get(decision.draft_id)
                        self._decisions.append((decision, draft))
                        self._condition.notify_all()
            except Exception as e:
                logger.error(f"Error processing ReviewDecision: {e}")
        self._subscription_id = self._event_bus.subscribe(
            topic=EventTopics.REVIEW_DECISION,
            subscriber_id="conversation_management_fetcher",
            handler=handler,
            filter={"action": ReviewAction.APPROVE.value}
        )
        logger.debug(f"EventDrivenReviewFetcher started, subscribed to {EventTopics.REVIEW_DECISION} (APPROVE only)")

    def stop(self) -> None:
        if self._subscription_id:
            self._event_bus.unsubscribe(self._subscription_id)
            self._subscription_id = None
        self._running = False
        with self._lock:
            self._condition.notify_all()

    def fetch_batch(self, batch_size: int = 5):
        import time
        decisions = []
        deadline = time.time() + 1.0
        while len(decisions) < batch_size and time.time() < deadline:
            with self._lock:
                if not self._decisions:
                    self._condition.wait(timeout=min(0.1, deadline - time.time()))
                    continue
                while self._decisions and len(decisions) < batch_size:
                    decision, draft = self._decisions.pop(0)
                    decisions.append((decision, draft))  # Pair with draft from cache
        return decisions

    def is_running(self) -> bool:
        return self._running

class EventDrivenConversationFetcher:
    """Event-driven fetcher that subscribes to THREAD_CLOSED topic and yields (ThreadClosedEvent, outcome_dict)."""
    def __init__(self, event_bus: EventBus):
        self._event_bus = event_bus
        self._items = []
        self._lock = __import__('threading').Lock()
        self._condition = __import__('threading').Condition(self._lock)
        self._subscription_id = None
        self._running = False

    def start(self) -> None:
        import threading
        from kernel.models import ThreadClosedEvent
        with self._lock:
            if self._running:
                return
            self._running = True
        def handler(event_data):
            try:
                thread_closed = ThreadClosedEvent.model_validate(event_data)
                outcome = {
                    "trainee_id": thread_closed.trainee_id,
                    "sortie_score": 85.0,
                    "safety_events": 0,
                    "instructor_rating": 4.0,
                    "self_assessment": 4.0,
                    "timestamp": int(__import__('time').time() * 1000)
                }
                with self._lock:
                    self._items.append((thread_closed, outcome))
                    self._condition.notify_all()
            except Exception as e:
                logger.error(f"Error processing ThreadClosedEvent: {e}")
        self._subscription_id = self._event_bus.subscribe(
            topic=EventTopics.CONVERSATION_UPDATE,
            subscriber_id="feedback_learning_fetcher",
            handler=handler
        )
        logger.debug(f"EventDrivenConversationFetcher started, subscribed to {EventTopics.CONVERSATION_UPDATE}")
        logger.debug("EventDrivenConversationFetcher started, subscribed to THREAD_CLOSED")

    def stop(self) -> None:
        if self._subscription_id:
            self._event_bus.unsubscribe(self._subscription_id)
            self._subscription_id = None
        self._running = False
        with self._lock:
            self._condition.notify_all()

    def fetch_batch(self):
        import time
        items = []
        deadline = time.time() + 1.0
        while len(items) < 10 and time.time() < deadline:
            with self._lock:
                if not self._items:
                    self._condition.wait(timeout=min(0.1, deadline - time.time()))
                    continue
                while self._items and len(items) < 10:
                    item = self._items.pop(0)
                    items.append(item)
        return items

    def is_running(self) -> bool:
        return self._running

class IntegratedSystem:
    """Main system integrator that creates and manages all harnesses with proper event bus wiring."""
    def __init__(self):
        self.event_bus = EventBus()
        self.service_registry = ServiceRegistry()
        self._harnesses: dict = {}
        self._publishers: dict = {}
        self._fetchers: dict = {}  # Track custom fetchers for cleanup
        self._lock = __import__('threading').RLock()  # Shared lock for cross-fetcher synchronization
        self._registered = False

    def register_all_services(self) -> Dict[str, Any]:
        """Register all harnesses with the service registry and wire them up."""
        if self._registered:
            # Return a dictionary of service_id -> service info (as dict)
            services_list = self.service_registry.get_all_services()
            return {s.service_id: s.model_dump() for s in services_list}

        services = {}

        # 1. Signal Monitor Harness (starts the chain - generates initial signals)
        signal_fetcher = SignalFetcher()  # Keep original - generates from simulated sensors
        signal_filter = SignalFilter()
        signal_scorer = SignalScorer()
        signal_publisher = SignalPublisher(event_bus=self.event_bus, publisher_id="signal_monitor")
        signal_harness = SignalMonitorHarness(
            fetcher=signal_fetcher,
            filter_=signal_filter,
            scorer=signal_scorer,
            publisher=signal_publisher
        )
        self._harnesses["signal_monitor"] = signal_harness
        self._publishers["signal_monitor"] = signal_publisher
        services["signal_monitor"] = self.service_registry.register_service(
            service_id="signal_monitor",
            name="Signal Monitor Harness",
            version="1.0.0",
            endpoint=f"harness://signal_monitor",
            health_endpoint=f"harness://signal_monitor/health",
            schemas={},  # We don't have schema definitions yet
            capabilities=["signal_monitor"]
        )

        # 2. Prospect Identification Harness (consumes SignalEvents)
        prospect_fetcher = EventDrivenSignalEventFetcher(event_bus=self.event_bus)
        prospect_scorer = ProspectorScorer()
        prospect_publisher = ProspectorPublisher(event_bus=self.event_bus, publisher_id="prospect_identification")
        prospect_harness = ProspectorHarness(
            fetcher=prospect_fetcher,
            scorer=prospect_scorer,
            publisher=prospect_publisher
        )
        self._harnesses["prospect_identification"] = prospect_harness
        self._publishers["prospect_identification"] = prospect_publisher
        self._fetchers["prospect_identification"] = prospect_fetcher
        services["prospect_identification"] = self.service_registry.register_service(
            service_id="prospect_identification",
            name="Prospect Identification Harness",
            version="1.0.0",
            endpoint=f"harness://prospect_identification",
            health_endpoint=f"harness://prospect_identification/health",
            schemas={},
            capabilities=["prospect_identification"]
        )

        # 3. Research Harness (consumes ProspectCandidates)
        research_fetcher = EventDrivenProspectorFetcher(event_bus=self.event_bus)
        research_processor = ResearchProcessor()
        research_publisher = ResearchPublisher(event_bus=self.event_bus, publisher_id="research")
        research_harness = ResearchHarness(
            fetcher=research_fetcher,
            processor=research_processor,
            publisher=research_publisher
        )
        self._harnesses["research"] = research_harness
        self._publishers["research"] = research_publisher
        self._fetchers["research"] = research_fetcher
        services["research"] = self.service_registry.register_service(
            service_id="research",
            name="Research Harness",
            version="1.0.0",
            endpoint=f"harness://research",
            health_endpoint=f"harness://research/health",
            schemas={},
            capabilities=["research"]
        )

        # 4. Outreach Generation Harness (consumes ResearchPacks)
        outreach_fetcher = EventDrivenResearchFetcher(event_bus=self.event_bus)
        modality_selector = ModalitySelector()
        prompt_renderer = PromptRenderer()
        llm_generator = LLMGenerator()
        post_processor = OutreachPostProcessor()
        outreach_publisher = OutreachPublisher(event_bus=self.event_bus, publisher_id="outreach_generation")
        outreach_harness = OutreachHarness(
            fetcher=outreach_fetcher,
            modality_selector=modality_selector,
            prompt_renderer=prompt_renderer,
            llm_generator=llm_generator,
            post_processor=post_processor,
            publisher=outreach_publisher
        )
        self._harnesses["outreach_generation"] = outreach_harness
        self._publishers["outreach_generation"] = outreach_publisher
        self._fetchers["outreach_generation"] = outreach_fetcher
        services["outreach_generation"] = self.service_registry.register_service(
            service_id="outreach_generation",
            name="Outreach Generation Harness",
            version="1.0.0",
            endpoint=f"harness://outreach_generation",
            health_endpoint=f"harness://outreach_generation/health",
            schemas={},
            capabilities=["outreach_generation"]
        )

        # 5. Human Review Harness (consumes OutreachDrafts)
        human_review_fetcher = EventDrivenOutreachFetcher(event_bus=self.event_bus)
        human_reviewer = HumanReviewReviewer()
        review_governor = ReviewGovernor()
        human_review_publisher = OutreachDraftPublisher(event_bus=self.event_bus, publisher_id="human_review")
        human_review_harness = HumanReviewHarness(
            fetcher=human_review_fetcher,
            reviewer=human_reviewer,
            governor=review_governor,
            publisher=human_review_publisher
        )
        self._harnesses["human_review"] = human_review_harness
        self._publishers["human_review"] = human_review_publisher
        self._fetchers["human_review"] = human_review_fetcher
        
        # Store outreach drafts for the review fetcher to use
        # We need to add a subscription to cache outreach drafts for pairing with review decisions
        self._outreach_draft_cache = {}
        
        def cache_draft_handler(event_data):
            try:
                draft = OutreachDraft.model_validate(event_data)
                with self._lock:
                    self._outreach_draft_cache[draft.draft_id] = draft
            except Exception as e:
                logger.error(f"Error caching draft: {e}")
        
        self._draft_cache_sub = self.event_bus.subscribe(
            topic=EventTopics.OUTREACH_DRAFT,
            subscriber_id="review_fetcher_draft_cache",
            handler=cache_draft_handler
        )
        logger.debug("Added outreach draft cache subscription for review fetcher")
        
        services["human_review"] = self.service_registry.register_service(
            service_id="human_review",
            name="Human Review Harness",
            version="1.0.0",
            endpoint=f"harness://human_review",
            health_endpoint=f"harness://human_review/health",
            schemas={},
            capabilities=["human_review"]
        )

        # 6. Conversation Management Harness (consumes ReviewDecisions)
        conversation_fetcher = EventDrivenReviewFetcher(event_bus=self.event_bus, draft_cache=self._outreach_draft_cache, lock=self._lock)
        thread_factory = ThreadFactory()
        delivery_manager = DeliveryManager()
        action_manager = ActionManager()
        qa_manager = QAManager()
        conversation_publisher = ConversationPublisher(event_bus=self.event_bus, publisher_id="conversation_management")
        conversation_harness = ConversationHarness(
            fetcher=conversation_fetcher,
            factory=thread_factory,
            delivery_manager=delivery_manager,
            action_manager=action_manager,
            qa_manager=qa_manager,
            publisher=conversation_publisher
        )
        self._harnesses["conversation_management"] = conversation_harness
        self._publishers["conversation_management"] = conversation_publisher
        self._fetchers["conversation_management"] = conversation_fetcher
        services["conversation_management"] = self.service_registry.register_service(
            service_id="conversation_management",
            name="Conversation Management Harness",
            version="1.0.0",
            endpoint=f"harness://conversation_management",
            health_endpoint=f"harness://conversation_management/health",
            schemas={},
            capabilities=["conversation_management"]
        )

        # 7. Feedback/Learning Harness (consumes ThreadClosedEvents)
        conversation_fetcher_fl = EventDrivenConversationFetcher(event_bus=self.event_bus)
        feedback_learning_harness = FeedbackLearningHarness()
        self._harnesses["feedback_learning"] = feedback_learning_harness
        self._fetchers["feedback_learning"] = conversation_fetcher_fl
        services["feedback_learning"] = self.service_registry.register_service(
            service_id="feedback_learning",
            name="Feedback/Learning Harness",
            version="1.0.0",
            endpoint=f"harness://feedback_learning",
            health_endpoint=f"harness://feedback_learning/health",
            schemas={},
            capabilities=["feedback_learning"]
        )

        # 8. Governance Harness (consumes from multiple event bus topics directly)
        gov_publisher = GovernancePublisher(event_bus=self.event_bus)
        gov_harness = GovernanceHarness(event_bus=self.event_bus)
        self._harnesses["governance"] = gov_harness
        self._publishers["governance"] = gov_publisher
        services["governance"] = self.service_registry.register_service(
            service_id="governance",
            name="Governance Harness",
            version="1.0.0",
            endpoint=f"harness://governance",
            health_endpoint=f"harness://governance/health",
            schemas={},
            capabilities=["governance"]
        )

        self._registered = True
        logger.info(f"Registered {len(services)} harnesses with service registry")
        return services

    def start_all(self) -> None:
        """Start all harnesses and their associated fetchers."""
        for name, fetcher in self._fetchers.items():
            if hasattr(fetcher, 'start'):
                fetcher.start()
                logger.debug(f"Started fetcher for {name}")
        for name, harness in self._harnesses.items():
            if hasattr(harness, 'start'):
                harness.start()
                logger.debug(f"Started harness: {name}")
        import time
        time.sleep(0.5)

    def stop_all(self) -> None:
        """Stop all harnesses and their associated fetchers."""
        for name, harness in self._harnesses.items():
            if hasattr(harness, 'stop'):
                harness.stop()
                logger.debug(f"Stopped harness: {name}")
        for name, fetcher in self._fetchers.items():
            if hasattr(fetcher, 'stop'):
                fetcher.stop()
                logger.debug(f"Stopped fetcher for {name}")

    def get_system_status(self) -> dict:
        """Get comprehensive system status."""
        status = {
            "event_bus": {
                "subscriptions": len(self.event_bus._subscriptions) if hasattr(self.event_bus, '_subscriptions') else 0,
                "running": getattr(self.event_bus, '_running', False)
            },
            "service_registry": {
                "services": len(self.service_registry.get_all_services()),
                "service_list": [s.model_dump() for s in self.service_registry.get_all_services()]
            },
            "harnesses": {},
            "fetchers": {}
        }
        for name, harness in self._harnesses.items():
            if hasattr(harness, 'get_status'):
                status["harnesses"][name] = harness.get_status()
            elif hasattr(harness, 'is_running'):
                status["harnesses"][name] = {
                    "running": harness.is_running(),
                    "harness_type": type(harness).__name__
                }
            else:
                status["harnesses"][name] = {
                    "harness_type": type(harness).__name__
                }
        for name, fetcher in self._fetchers.items():
            if hasattr(fetcher, 'is_running'):
                status["fetchers"][name] = {
                    "running": fetcher.is_running(),
                    "fetcher_type": type(fetcher).__name__
                }
            else:
                status["fetchers"][name] = {
                    "fetcher_type": type(fetcher).__name__
                }
        return status

    def get_harness(self, name: str):
        return self._harnesses.get(name)

    def get_publisher(self, name: str):
        return self._publishers.get(name)

def create_integrated_system() -> IntegratedSystem:
    """Factory function to create an integrated system instance."""
    return IntegratedSystem()

# Alias for backward compatibility with tests
IntegratedHarnessSystem = IntegratedSystem