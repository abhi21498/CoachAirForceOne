"""
Research Harness.
Orchestrates the fetcher, processor, rank filter, and publisher to convert signal events into ranked research packs.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import List, Optional

from harnesses.research.fetcher import ResearchFetcher
from harnesses.research.processor import ResearchProcessor
from harnesses.research.rank_filter import ResearchRankFilter
from harnesses.research.publisher import ResearchPublisher
from kernel.models import ProspectCandidate, ResearchPack

logger = logging.getLogger(__name__)


class ResearchHarness:
    """
    Main harness for research processing.
    """

    def __init__(
        self,
        fetcher: Optional[ResearchFetcher] = None,
        processor: Optional[ResearchProcessor] = None,
        rank_filter: Optional[ResearchRankFilter] = None,
        publisher: Optional[ResearchPublisher] = None,
        batch_size: int = 10,
        enable_logging: bool = True
    ):
        """
        Initialize the harness with its components.

        Args:
            fetcher: Component to fetch prospect candidates.
            processor: Component to process prospect candidates into research packs.
            rank_filter: Component to rank research packs.
            publisher: Component to publish research packs.
            batch_size: Number of prospects to process in a batch before ranking and publishing.
            enable_logging: Whether to enable debug logging.
        """
        self.fetcher = fetcher or ResearchFetcher()
        self.processor = processor or ResearchProcessor()
        self.rank_filter = rank_filter or ResearchRankFilter()
        self.publisher = publisher or ResearchPublisher()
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
        self.logger.info("Starting research harness...")

        try:
            while not self._stop_event.is_set():
                # Check duration limit
                if duration_seconds is not None:
                    elapsed = time.time() - start_time
                    if elapsed >= duration_seconds:
                        self.logger.info(f"Duration limit of {duration_seconds}s reached.")
                        break

                # Fetch a batch of prospect candidates
                prospect_batch: List[ProspectCandidate] = self.fetcher.fetch_batch(batch_size=self.batch_size)

                if not prospect_batch:
                    # No prospects in this interval, sleep a bit and continue
                    time.sleep(0.1)
                    continue

                self.logger.debug(f"Processing batch of {len(prospect_batch)} prospect candidates")

                # Process each prospect to get research packs
                research_packs: List[ResearchPack] = []
                for prospect in prospect_batch:
                    try:
                        pack = self.processor.process_prospect(prospect)
                        research_packs.append(pack)
                    except Exception as e:
                        self.logger.error(f"Failed to process prospect {prospect.prospect_id}: {e}")

                if not research_packs:
                    self.logger.warning("No research packs generated from prospect batch")
                    continue

                # Rank the research packs
                ranked_packs = self.rank_filter.rank(research_packs, top_n=len(research_packs))

                # Publish each ranked research pack
                for pack in ranked_packs:
                    try:
                        event_id = self.publisher.publish(pack)
                        self.logger.debug(
                            f"Published research pack {pack.pack_id} (confidence: {pack.confidence:.2f}) with event ID {event_id}"
                        )
                    except Exception as e:
                        self.logger.error(f"Failed to publish research pack {pack.pack_id}: {e}")

                # Sleep briefly to avoid busy-waiting
                time.sleep(0.1)

        except Exception as e:
            self.logger.error(f"Error in processing loop: {e}", exc_info=True)
        finally:
            self.logger.info("Research harness stopped.")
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
            "processor": self.processor.__class__.__name__,
            "rank_filter": self.rank_filter.__class__.__name__,
            "publisher": self.publisher.get_stats() if hasattr(self.publisher, 'get_stats') else {}
        }


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    harness = ResearchHarness()
    try:
        harness.start(duration_seconds=5)  # Run for 5 seconds
        while harness.is_running():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        harness.stop()
        print("Final status:", harness.get_status())