"""
Conversation Management Harness.
Orchestrates the fetcher, factory, delivery, state machine, action manager, QA manager, and publisher
to manage coaching conversations from approval to closure.
"""

from __future__ import annotations

import threading
import time
import random
from typing import List, Tuple, Optional, Dict, Any

from harnesses.conversation_management.fetcher import ConversationFetcher
from harnesses.conversation_management.factory import ThreadFactory
from harnesses.conversation_management.delivery import DeliveryManager
from harnesses.conversation_management.statemachine import ConversationStateMachine
from harnesses.conversation_management.actionmanager import ActionManager
from harnesses.conversation_management.qamanager import QAManager
from harnesses.conversation_management.publisher import ConversationPublisher
from kernel.models import (
    ConversationThread,
    OutreachDraft,
    ReviewDecision,
    Modality,
    ReviewAction,
    ReviewRole,
    ThreadState,
    generate_id,
    now_ms,
)

import logging

logger = logging.getLogger(__name__)

class ConversationHarness:
    """
    Main harness for conversation management.
    """

    def __init__(
        self,
        fetcher: Optional[ConversationFetcher] = None,
        factory: Optional[ThreadFactory] = None,
        delivery_manager: Optional[DeliveryManager] = None,
        action_manager: Optional[ActionManager] = None,
        qa_manager: Optional[QAManager] = None,
        publisher: Optional[ConversationPublisher] = None,
        event_bus: Optional[object] = None,  # We'll pass to publisher if needed
        batch_size: int = 5,
        check_interval: float = 1.0,
        enable_logging: bool = True,
    ):
        """
        Initialize the harness with its components.

        Args:
            fetcher: Component to fetch approved decisions and drafts.
            factory: Component to create threads from decisions and drafts.
            delivery_manager: Component to deliver drafts to trainees.
            action_manager: Component to manage actions and reminders.
            qa_manager: Component to manage Q&A.
            publisher: Component to publish events to the event bus.
            event_bus: The event bus to use for publishing (if publisher needs it).
            batch_size: Number of decision-draft pairs to fetch per batch.
            check_interval: How often (in seconds) to check for actions and reminders.
            enable_logging: Whether to enable debug logging.
        """
        self.fetcher = fetcher or ConversationFetcher()
        self.factory = factory or ThreadFactory()
        self.delivery_manager = delivery_manager or DeliveryManager()
        self.action_manager = action_manager or ActionManager()
        self.qa_manager = qa_manager or QAManager()
        self.publisher = publisher or ConversationPublisher(event_bus=event_bus)
        self.event_bus = event_bus  # kept for potential direct use
        self.batch_size = batch_size
        self.check_interval = check_interval
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        # Active threads being monitored for actions and reminders
        self._active_threads: Dict[str, Dict[str, Any]] = {}
        # Lock for thread-safe access to _active_threads
        self._lock = threading.Lock()

        if enable_logging:
            logging.basicConfig(level=logging.INFO)
        else:
            logging.basicConfig(level=logging.WARNING)

        self.logger = logging.getLogger(self.__class__.__name__)

    def _process_loop(self, duration_seconds: Optional[float] = None):
        """
        Main processing loop.

        Args:
            duration_seconds: How long to run (None for indefinite until stopped).
        """
        start_time = time.time()
        self.logger.info("Starting conversation management harness...")

        try:
            while not self._stop_event.is_set():
                # Check duration limit at the start of the iteration
                if duration_seconds is not None:
                    elapsed = time.time() - start_time
                    if elapsed >= duration_seconds:
                        self.logger.info(f"Duration limit of {duration_seconds}s reached.")
                        break

                # 1. Fetch a batch of approved decisions and drafts
                try:
                    batch: List[Tuple[ReviewDecision, OutreachDraft]] = self.fetcher.fetch_batch(batch_size=self.batch_size)
                except Exception as e:
                    self.logger.error(f"Failed to fetch batch: {e}")
                    time.sleep(self.check_interval)
                    continue

                if not batch:
                    self.logger.debug("No approved decisions in this batch, sleeping.")
                    time.sleep(self.check_interval)
                    continue

                self.logger.debug(f"Fetched batch of {len(batch)} decision-draft pairs")

                # 2. Process each decision-draft pair in the batch
                for decision, draft in batch:
                    # Check for stop condition and duration before processing each pair
                    if self._stop_event.is_set():
                        break
                    if duration_seconds is not None:
                        elapsed = time.time() - start_time
                        if elapsed >= duration_seconds:
                            self.logger.info(f"Duration limit of {duration_seconds}s reached during batch processing.")
                            break

                    # We only process APPROVE decisions
                    if decision.action != ReviewAction.APPROVE:
                        self.logger.debug(f"Skipping decision {decision.decision_id} with action {decision.action}")
                        continue

                    try:
                        # 2a. Create thread from decision and draft
                        thread = self.factory.create_thread(decision, draft)
                        self.logger.debug(
                            f"Created thread {thread.thread_id} for prospect {thread.prospect_id}"
                        )

                        # 2b. Publish thread.created event
                        try:
                            event_id = self.publisher.publish_thread_created(thread, draft, decision)
                            self.logger.debug(
                                f"Published thread.created event {event_id} for thread {thread.thread_id}"
                            )
                        except Exception as e:
                            self.logger.error(
                                f"Failed to publish thread.created for thread {thread.thread_id}: {e}",
                                exc_info=True,
                            )
                            # Continue processing; we can still try to deliver

                        # 2c. Attempt delivery of the draft
                        success, receipt = self.delivery_manager.deliver(thread)
                        if success:
                            # Update thread with delivery info
                            old_state = thread.state
                            thread.state = ThreadState.DELIVERED
                            thread.delivered_at = receipt.get("timestamp") if receipt else now_ms()
                            # Publish state change and delivery event
                            try:
                                ev_id1 = self.publisher.publish_thread_state_changed(
                                    thread, old_time_state:=old_state, ThreadState.DELIVERED, "DELIVERY_RECEIPT"
                                )
                                ev_id2 = self.publisher.publish_thread_delivered(
                                    thread,
                                    receipt.get("channel", "UNKNOWN"),
                                    receipt.get("delivery_receipt", ""),
                                )
                                self.logger.debug(
                                    f"Published delivery events for thread {thread.thread_id}: state_change {ev_id1}, delivery {ev_id2}"
                                )
                            except Exception as e:
                                self.logger.error(
                                    f"Failed to publish delivery events for thread {thread.thread_id}: {e}",
                                    exc_info=True,
                                )

                            # Simulate trainee acknowledgment after a short delay
                            time.sleep(0.05)  # 50ms sim
                            old_state = thread.state
                            thread.state = ThreadState.ACKNOWLEDGED
                            thread.acknowledged_at = now_ms()
                            try:
                                ev_id1 = self.publisher.publish_thread_state_changed(
                                    thread, old_state, ThreadState.ACKNOWLEDGED, "TRAINEE_ACK"
                                )
                                ev_id2 = self.publisher.publish_thread_acknowledged(thread, thread.trainee_id)
                                self.logger.debug(
                                    f"Published ack events for thread {thread.thread_id}: state_change {ev_id1}, ack {ev_id2}"
                                )
                            except Exception as e:
                                self.logger.error(
                                    f"Failed to publish ack events for thread {thread.thread_id}: {e}",
                                    exc_info=True,
                                )

                            # Publish actions created (from factory)
                            for action in thread.actions:
                                try:
                                    ev_id = self.publisher.publish_action_created(thread, action)
                                    self.logger.debug(
                                        f"Published action.created for action {action.get('action_id')}: {ev_id}"
                                    )
                                except Exception as e:
                                    self.logger.error(
                                        f"Failed to publish action.created for thread {thread.thread_id}: {e}",
                                        exc_info=True,
                                    )

                            # Check if there are any actions
                            if len(thread.actions) == 0:
                                # No actions, go directly to completed
                                old_state = thread.state
                                thread.state = ThreadState.COMPLETED
                                try:
                                    ev_id1 = self.publisher.publish_thread_state_changed(
                                        thread, old_state, ThreadState.COMPLETED, "NO_ACTIONS"
                                    )
                                    ev_id2 = self.publisher.publish_thread_closed(
                                        thread, ThreadState.COMPLETED, "No actions required"
                                    )
                                    self.logger.debug(
                                        f"Published completion events for thread {thread.thread_id}: state_change {ev_id1}, close {ev_id2}"
                                    )
                                except Exception as e:
                                    self.logger.error(
                                        f"Failed to publish completion events for thread {thread.thread_id}: {e}",
                                        exc_info=True,
                                    )
                                # No need to add to active threads
                            else:
                                # There are actions, go to action pending
                                old_state = thread.state
                                thread.state = ThreadState.ACTION_PENDING
                                try:
                                    ev_id = self.publisher.publish_thread_state_changed(
                                        thread, old_state, ThreadState.ACTION_PENDING, "CHECK_ACTIONS"
                                    )
                                    self.logger.debug(
                                        f"Published state change to ACTION_PENDING for thread {thread.thread_id}: {ev_id}"
                                    )
                                except Exception as e:
                                    self.logger.error(
                                        f"Failed to publish state change for thread {thread.thread_id}: {e}",
                                        exc_info=True,
                                    )
                                # Add to active threads for monitoring
                                with self._lock:
                                    self._active_threads[thread.thread_id] = {
                                        "thread": thread,
                                        "last_reminder_check": now_ms(),
                                    }
                                    self.logger.debug(
                                        f"Added thread {thread.thread_id} to active monitoring. "
                                        f"Total active: {len(self._active_threads)}"
                                    )
                        else:
                            # Delivery failed
                            self.logger.warning(
                                f"Delivery failed for thread {thread.thread_id}. "
                                f"Will retry in next batch (if fetcher retains state)."
                            )
                            # We could increment a failure count and eventually escalate,
                            # but for simplicity we just log and continue.
                            # The fetcher does not retain state, so this decision-draft pair is lost.
                            # In a real system, we would have a dead letter queue or retry mechanism.
                            pass

                    except Exception as e:
                        self.logger.error(
                            f"Error processing decision-draft pair: {e}",
                            exc_info=True,
                        )
                        # Continue to the next pair

                # 3. Process active threads for action completions, reminders, and escalations
                current_time = now_ms()
                with self._lock:
                    active_items = list(self._active_threads.items())
                for thread_id, data in active_items:
                    # Check for stop condition and duration
                    if self._stop_event.is_set():
                        break
                    if duration_seconds is not None:
                        elapsed = time.time() - start_time
                        if elapsed >= duration_seconds:
                            self.logger.info(f"Duration limit of {duration_seconds}s reached during active processing.")
                            break

                    thread = data["thread"]
                    # Skip if thread is no longer in a state we monitor
                    if thread.state not in (ThreadState.ACTION_PENDING,):
                        with self._lock:
                            if thread_id in self._active_threads:
                                del self._active_threads[thread_id]
                                self.logger.debug(
                                    f"Removed thread {thread.thread_id} from active monitoring (state: {thread.state.value})."
                                )
                        continue

                    # Simulate trainee completing an action (if any incomplete)
                    incomplete_actions = [a for a in thread.actions if a.get("status") != "COMPLETED"]
                    if incomplete_actions and random.random() < 0.2:  # 20% chance per check to complete an action
                        action = random.choice(incomplete_actions)
                        action["status"] = "COMPLETED"
                        action["completed_at"] = current_time
                        action["evidence"] = f"Simulated evidence for {action['action_id']}"
                        try:
                            ev_id = self.publisher.publish_action_completed(
                                thread, action, action["evidence"]
                            )
                            self.logger.debug(
                                f"Published action.completed for action {action.get('action_id')}: {ev_id}"
                            )
                        except Exception as e:
                            self.logger.error(
                                f"Failed to publish action.completed for thread {thread.thread_id}: {e}",
                                exc_info=True,
                            )
                        # Check if all actions are now done
                        if all(a.get("status") == "COMPLETED" for a in thread.actions):
                            old_state = thread.state
                            thread.state = ThreadState.COMPLETED
                            try:
                                ev_id1 = self.publisher.publish_thread_state_changed(
                                    thread, old_state, ThreadState.COMPLETED, "ALL_ACTIONS_COMPLETED"
                                )
                                ev_id2 = self.publisher.publish_thread_closed(
                                    thread, ThreadState.COMPLETED, "All actions completed"
                                )
                                self.logger.debug(
                                    f"Published completion events for thread {thread.thread_id}: state_change {ev_id1}, close {ev_id2}"
                                )
                            except Exception as e:
                                self.logger.error(
                                    f"Failed to publish completion events for thread {thread.thread_id}: {e}",
                                    exc_info=True,
                                )
                            # Remove from active threads
                            with self._lock:
                                if thread_id in self._active_threads:
                                    del self._active_threads[thread_id]
                                    self.logger.debug(
                                        f"Removed thread {thread.thread_id} from active monitoring (completed)."
                                    )
                            continue  # Skip remainder of processing for this thread

                    # Check for reminders and escalation
                    try:
                        reminders_due = self.action_manager.get_reminder_due_actions(thread, current_time)
                        for action, rem_num in reminders_due:
                            # Increment reminder count and record time
                            action["reminder_count"] = (action.get("reminder_count") or 0) + 1
                            action["last_reminder_at"] = current_time
                            self.logger.debug(
                                f"Reminder #{action['reminder_count']} due for action {action.get('action_id')} in thread {thread.thread_id}"
                            )
                            # In a real system, we would send a reminder notification (email, in-app, etc.)
                            # We'll simulate by logging; could also publish a notification.reminder event.
                            # For now, we just update the action.

                        # Check if we should escalate (after 2 reminders and any action overdue)
                        if self.action_manager.should_escalate(thread, current_time):
                            old_state = thread.state
                            thread.state = ThreadState.ESCALATED
                            thread.escalation_level = (thread.escalation_level or 0) + 1
                            try:
                                ev_id = self.publisher.publish_thread_state_changed(
                                    thread, old_state, ThreadState.ESCALATED, "ESCALATION_TRIGGERED"
                                )
                                self.logger.debug(
                                    f"Published escalation event for thread {thread.thread_id}: {ev_id}"
                                )
                            except Exception as e:
                                self.logger.error(
                                    f"Failed to publish escalation event for thread {thread.thread_id}: {e}",
                                    exc_info=True,
                                )
                            # Simulate supervisor resolving the escalation after a short delay
                            time.sleep(0.05)
                            # Assume supervisor resolves by extending due date or reassigning; we'll just mark as completed for simplicity
                            old_state = thread.state
                            thread.state = ThreadState.COMPLETED
                            try:
                                ev_id1 = self.publisher.publish_thread_state_changed(
                                    thread, old_state, ThreadState.COMPLETED, "SUPERVISOR_RESOLVE"
                                )
                                ev_id2 = self.publisher.publish_thread_closed(
                                    thread, ThreadState.COMPLETED, "Escalation resolved by supervisor"
                                )
                                self.logger.debug(
                                    f"Published resolution events for thread {thread.thread_id}: state_change {ev_id1}, close {ev_id2}"
                                )
                            except Exception as e:
                                self.logger.error(
                                    f"Failed to publish resolution events for thread {thread.thread_id}: {e}",
                                    exc_info=True,
                                )
                            # Remove from active threads
                            with self._lock:
                                if thread_id in self._active_threads:
                                    del self._active_threads[thread_id]
                                    self.logger.debug(
                                        f"Removed thread {thread.thread_id} from active monitoring (escalation resolved)."
                                    )
                    except Exception as e:
                        self.logger.error(
                            f"Error processing reminders/escalation for thread {thread.thread_id}: {e}",
                            exc_info=True,
                        )

                # 4. Sleep to avoid busy waiting
                time.sleep(self.check_interval)

        except Exception as e:
            self.logger.error(f"Error in processing loop: {e}", exc_info=True)
        finally:
            self.logger.info("Conversation management harness stopped.")
            self._running = False

    def start(self, duration_seconds: Optional[float] = None):
        """
        Start the harness in a background thread.

        Args:
            duration_seconds: How long to run (None for indefinite until stop() is called).
        """
        if self._running:
            self.logger.warning("Harness is already running.")
            return

        self._running = True
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._process_loop,
            args=(duration_seconds,),
            daemon=True
        )
        self._thread.start()
        self.logger.info("Harness started.")

    def stop(self):
        """Stop the harness."""
        if not self._running:
            self.logger.warning("Harness is not running.")
            return

        self.logger.info("Stopping harness...")
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5.0)
        self._running = False
        self.logger.info("Harness stopped.")

    def is_running(self) -> bool:
        """Check if the harness is currently running."""
        return self._running

    def get_status(self) -> dict:
        """Get the current status of all components."""
        with self._lock:
            active_count = len(self._active_threads)
        return {
            "harness": {
                "running": self._running,
                "thread_alive": self._thread.is_alive() if self._thread else False,
                "active_threads": active_count,
            },
            "fetcher": self.fetcher.__class__.__name__,
            "factory": self.factory.__class__.__name__,
            "delivery_manager": self.delivery_manager.__class__.__name__,
            "action_manager": self.action_manager.__class__.__name__,
            "qa_manager": self.qa_manager.__class__.__name__,
            "publisher": self.publisher.get_stats() if hasattr(self.publisher, 'get_stats') else {},
        }


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    harness = ConversationHarness(batch_size=2)
    try:
        harness.start(duration_seconds=10.0)  # Run for 10 seconds
        while harness.is_running():
            time.sleep(0.5)
            print("Harness is still running...")
    except KeyboardInterrupt:
        pass
    finally:
        harness.stop()
        print("Final status:", harness.get_status())