"""
Signal Monitoring Harness.
Orchestrates the fetcher, filter, scorer, and publisher to process telemetry signals.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Optional

from harnesses.signal_monitor.fetcher import SignalFetcher, RawSignal
from harnesses.signal_monitor.filter import SignalFilter
from harnesses.signal_monitor.scorer import SignalScorer
from harnesses.signal_monitor.publisher import SignalPublisher

logger = logging.getLogger(__name__)


class SignalMonitorHarness:
    """
    Main harness for signal monitoring.
    """

    def __init__(
        self,
        fetcher: Optional[SignalFetcher] = None,
        filter_: Optional[SignalFilter] = None,
        scorer: Optional[SignalScorer] = None,
        publisher: Optional[SignalPublisher] = None,
        enable_logging: bool = True
    ):
        """
        Initialize the harness with its components.

        Args:
            fetcher: Component to fetch raw signals.
            filter_: Component to filter and normalize signals.
            scorer: Component to score filtered signals.
            publisher: Component to publish scored signals.
            enable_logging: Whether to enable debug logging.
        """
        self.fetcher = fetcher or SignalFetcher()
        self.filter_ = filter_ or SignalFilter()
        self.scorer = scorer or SignalScorer()
        self.publisher = publisher or SignalPublisher()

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
        self.logger.info("Starting signal monitor harness...")

        try:
            while not self._stop_event.is_set():
                # Check duration limit
                if duration_seconds is not None:
                    elapsed = time.time() - start_time
                    if elapsed >= duration_seconds:
                        self.logger.info(f"Duration limit of {duration_seconds}s reached.")
                        break

                # Fetch a batch of raw signals
                raw_signals = self.fetcher.fetch_batch(batch_size=10)
                self.logger.debug(f"Fetched {len(raw_signals)} raw signals")

                for raw_signal in raw_signals:
                    if self._stop_event.is_set():
                        break

                    # Filter the raw signal
                    event = self.filter_.filter_raw_signal(raw_signal)
                    if event is None:
                        continue

                    # Score the event
                    scored_event = self.scorer.score_event(event)

                    # Publish the scored event
                    try:
                        event_id = self.publisher.publish(scored_event)
                        self.logger.debug(
                            f"Published event {event_id} "
                            f"(type: {scored_event.event_type}, "
                            f"severity: {scored_event.severity}, "
                            f"score: {scored_event.payload.get('score', 'N/A')})"
                        )
                    except Exception as e:
                        self.logger.error(f"Failed to publish event: {e}")

                # Sleep briefly to avoid busy-waiting
                time.sleep(0.1)

        except Exception as e:
            self.logger.error(f"Error in processing loop: {e}", exc_info=True)
        finally:
            self.logger.info("Signal monitor harness stopped.")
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
            "filter": self.filter_.__class__.__name__,
            "scorer": self.scorer.__class__.__name__,
            "publisher": self.publisher.get_stats() if hasattr(self.publisher, 'get_stats') else {}
        }


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    harness = SignalMonitorHarness()
    try:
        harness.start(duration_seconds=5)  # Run for 5 seconds
        while harness.is_running():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        harness.stop()
        print("Final status:", harness.get_status())