"""
Human Review Harness.
Orchestrates the fetcher, reviewer, governor, and publisher to process outreach drafts and publish review decisions.
"""

from __future__ import annotations

import threading
import time
from typing import List, Optional

from harnesses.human_review.fetcher import HumanReviewFetcher
from harnesses.human_review.reviewer import HumanReviewReviewer
from harnesses.human_review.governor import HumanReviewGovernanceValidator
from harnesses.human_review.publisher import HumanReviewPublisher
from kernel.event_bus import EventBus
from kernel.models import OutreachDraft

import logging

logger = logging.getLogger(__name__)

class HumanReviewHarness:
    """
    Main harness for human review.
    """

    def __init__(
        self,
        fetcher: Optional[HumanReviewFetcher] = None,
        reviewer: Optional[HumanReviewReviewer] = None,
        governor: Optional[HumanReviewGovernanceValidator] = None,
        publisher: Optional[HumanReviewPublisher] = None,
        event_bus: Optional[EventBus] = None,
        batch_size: int = 10,
        enable_logging: bool = True,
    ):
        """
        Initialize the harness with its components.

        Args:
            fetcher: Component to fetch outreach drafts.
            reviewer: Component to review drafts and make decisions.
            governor: Component to validate edited content.
            publisher: Component to publish review decisions.
            event_bus: The event bus to use for publishing.
            batch_size: Number of drafts to process in a batch.
            enable_logging: Whether to enable debug logging.
        """
        self.fetcher = fetcher or HumanReviewFetcher()
        self.reviewer = reviewer or HumanReviewReviewer()
        self.governor = governor or HumanReviewGovernanceValidator()
        self.publisher = publisher or HumanReviewPublisher(event_bus=event_bus)
        self.event_bus = event_bus or EventBus()
        self.batch_size = batch_size
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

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
        self.logger.info("Starting human review harness...")

        try:
            while not self._stop_event.is_set():
                # Check duration limit at the start of the batch
                if duration_seconds is not None:
                    elapsed = time.time() - start_time
                    if elapsed >= duration_seconds:
                        self.logger.info(f"Duration limit of {duration_seconds}s reached.")
                        break

                # Fetch a batch of outreach drafts
                drafts: List[OutreachDraft] = self.fetcher.fetch_batch(batch_size=self.batch_size)

                if not drafts:
                    self.logger.debug("No drafts fetched in this batch, sleeping briefly.")
                    time.sleep(0.1)
                    continue

                self.logger.debug(f"Processing batch of {len(drafts)} outreach drafts")

                # Process each draft in the batch
                for draft in drafts:
                    # Check for stop condition and duration before processing each draft
                    if self._stop_event.is_set():
                        break
                    if duration_seconds is not None:
                        elapsed = time.time() - start_time
                        if elapsed >= duration_seconds:
                            self.logger.info(f"Duration limit of {duration_seconds}s reached during batch processing.")
                            break

                    try:
                        # 1. Review the draft
                        decision = self.reviewer.review(draft)
                        self.logger.debug(
                            f"Reviewer selected action {decision.action} for draft {draft.draft_id}"
                        )

                        # 2. If the action is EDIT, we need to validate the edited content through governance
                        if decision.action == "EDIT" and decision.modified_content is not None:
                            # Validate the modified content
                            is_cleared, violations = self.governor.validate(
                                decision.modified_content.content,
                                decision.modified_content.modality,
                            )
                            if is_cleared:
                                self.logger.debug(
                                    f"Governance cleared edited content for draft {draft.draft_id}"
                                )
                                # Keep the decision as EDIT
                            else:
                                # Governance blocked the edit
                                self.logger.warning(
                                    f"Governance blocked edited content for draft {draft.draft_id}: {violations}"
                                )
                                # Change the decision to REJECT and update the rationale
                                decision.action = "REJECT"
                                violation_msgs = "; ".join([v["message"] for v in violations])
                                decision.rationale = (
                                    f"Edited content failed governance validation: {violation_msgs}. "
                                    f"Original edit rationale: {decision.rationale}"
                                )
                                # Clear the modified content as it's not approved
                                decision.modified_content = None

                        # 3. Publish the decision
                        event_id = self.publisher.publish(decision)
                        self.logger.debug(
                            f"Published review decision {decision.decision_id} for draft {draft.draft_id} with event ID {event_id}"
                        )

                    except Exception as e:
                        self.logger.error(
                            f"Failed to process draft {draft.draft_id}: {e}",
                            exc_info=True,
                        )
                        # Optionally, we could send to dead letter queue or retry

                # If we broke out of the for loop due to stop or duration, break out of the while loop too
                if self._stop_event.is_set() or (duration_seconds is not None and time.time() - start_time >= duration_seconds):
                    break

                # Sleep briefly to avoid busy-waiting
                time.sleep(0.1)

        except Exception as e:
            self.logger.error(f"Error in processing loop: {e}", exc_info=True)
        finally:
            self.logger.info("Human review harness stopped.")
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
        return {
            "harness": {
                "running": self._running,
                "thread_alive": self._thread.is_alive() if self._thread else False
            },
            "fetcher": self.fetcher.__class__.__name__,
            "reviewer": self.reviewer.__class__.__name__,
            "governor": self.governor.__class__.__name__,
            "publisher": self.publisher.get_stats() if hasattr(self.publisher, 'get_stats') else {}
        }


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    harness = HumanReviewHarness()
    try:
        harness.start(duration_seconds=5)  # Run for 5 seconds
        while harness.is_running():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        harness.stop()
        print("Final status:", harness.get_status())