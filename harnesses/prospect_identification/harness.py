"""
Prospector Identification Harness.
Orchestrates fetcher, scorer, rank filter, and publisher to convert signal events into ranked prospect candidates.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import List, Optional

from harnesses.prospect_identification.fetcher import SignalEventFetcher
from harnesses.prospect_identification.scorer import ProspectorScorer
from harnesses.prospect_identification.rank_filter import ProspectorRankFilter
from harnesses.prospect_identification.publisher import ProspectorPublisher
from kernel.models import SignalEvent, ProspectCandidate

logger = logging.getLogger(__name__)


class ProspectorHarness:
    """
    Main harness for prospect identification.
    """

    def __init__(
        self,
        fetcher: Optional[SignalEventFetcher] = None,
        scorer: Optional[ProspectorScorer] = None,
        rank_filter: Optional[ProspectorRankFilter] = None,
        publisher: Optional[ProspectorPublisher] = None,
        batch_size: int = 10,
        enable_logging: bool = True
    ):
        """
        Initialize the harness with its components.

        Args:
            fetcher: Component to fetch signal events.
            scorer: Component to score signal events into prospect candidates.
            rank_filter: Component to rank prospect candidates.
            publisher: Component to publish prospect candidates.
            batch_size: Number of signals to process in a batch before ranking and publishing.
            enable_logging: Whether to enable debug logging.
        """
        self.fetcher = fetcher or SignalEventFetcher()
        self.scorer = scorer or ProspectorScorer()
        self.rank_filter = rank_filter or ProspectorRankFilter()
        self.publisher = publisher or ProspectorPublisher()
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
        self.logger.info("Starting prospect identification harness...")

        try:
            while not self._stop_event.is_set():
                # Check duration limit
                if duration_seconds is not None:
                    elapsed = time.time() - start_time
                    if elapsed >= duration_seconds:
                        self.logger.info(f"Duration limit of {duration_seconds}s reached.")
                        break

                # Fetch a batch of signals using a small time window to allow frequent stopping
                batch_duration = 0.1  # seconds
                signal_gen = self.fetcher.fetch_signal_events(duration_seconds=batch_duration)
                batch_signals: List[SignalEvent] = []
                for signal in signal_gen:
                    batch_signals.append(signal)
                    if len(batch_signals) >= self.batch_size:
                        break

                if not batch_signals:
                    # No signals in this interval, sleep a bit and continue
                    time.sleep(0.01)
                    continue

                self.logger.debug(f"Collected {len(batch_signals)} signal events for processing")

                # Score each signal to get prospect candidates
                prospects: List[ProspectCandidate] = []
                for signal in batch_signals:
                    try:
                        prospect = self.scorer.score_event(signal)
                        prospects.append(prospect)
                    except Exception as e:
                        self.logger.error(f"Failed to score signal {signal.event_id}: {e}")

                if not prospects:
                    self.logger.warning("No prospects generated from signal batch")
                    continue

                # Rank the prospects (we'll rank by score descending and take all)
                ranked_prospects = self.rank_filter.rank(prospects, top_n=len(prospects))

                # Publish each ranked prospect
                for prospect in ranked_prospects:
                    try:
                        event_id = self.publisher.publish(prospect)
                        self.logger.debug(
                            f"Published prospect {prospect.prospect_id} (score: {prospect.score}) with event ID {event_id}"
                        )
                    except Exception as e:
                        self.logger.error(f"Failed to publish prospect {prospect.prospect_id}: {e}")

                # Sleep a short time to avoid busy-waiting (but we already have a delay from the fetcher)
                time.sleep(0.01)

        except Exception as e:
            self.logger.error(f"Error in processing loop: {e}", exc_info=True)
        finally:
            self.logger.info("Prospector harness stopped.")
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
            "scorer": self.scorer.__class__.__name__,
            "rank_filter": self.rank_filter.__class__.__name__,
            "publisher": self.publisher.get_stats() if hasattr(self.publisher, 'get_stats') else {}
        }


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    harness = ProspectorHarness()
    try:
        harness.start(duration_seconds=5)  # Run for 5 seconds
        while harness.is_running():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        harness.stop()
        print("Final status:", harness.get_status())