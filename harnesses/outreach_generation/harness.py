"""
Outreach Generation Harness.
Orchestrates the fetcher, modality selector, prompt renderer, LLM generator,
post-processor, and publisher to generate outreach drafts from research packs.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import List, Optional, Tuple

from harnesses.outreach_generation.fetcher import OutreachFetcher
from harnesses.outreach_generation.modality_selector import ModalitySelector
from harnesses.outreach_generation.prompt_renderer import PromptRenderer
from harnesses.outreach_generation.llm_generator import LLMGenerator
from harnesses.outreach_generation.post_processor import OutreachPostProcessor
from harnesses.outreach_generation.publisher import OutreachPublisher
from kernel.models import ProspectCandidate, ResearchPack, Modality, OutreachDraft

logger = logging.getLogger(__name__)


class OutreachHarness:
    """
    Main harness for outreach generation.
    """

    def __init__(
        self,
        fetcher: Optional[OutreachFetcher] = None,
        modality_selector: Optional[ModalitySelector] = None,
        prompt_renderer: Optional[PromptRenderer] = None,
        llm_generator: Optional[LLMGenerator] = None,
        post_processor: Optional[OutreachPostProcessor] = None,
        publisher: Optional[OutreachPublisher] = None,
        batch_size: int = 10,
        enable_logging: bool = True,
    ):
        """
        Initialize the harness with its components.

        Args:
            fetcher: Component to fetch prospect-research pairs.
            modality_selector: Component to select the outreach modality.
            prompt_renderer: Component to render prompt templates.
            llm_generator: Component to generate content from prompts.
            post_processor: Component to validate and format LLM output.
            publisher: Component to publish outreach drafts.
            batch_size: Number of pairs to process in a batch.
            enable_logging: Whether to enable debug logging.
        """
        self.fetcher = fetcher or OutreachFetcher()
        self.modality_selector = modality_selector or ModalitySelector()
        self.prompt_renderer = prompt_renderer or PromptRenderer()
        self.llm_generator = llm_generator or LLMGenerator()
        self.post_processor = post_processor or OutreachPostProcessor()
        self.publisher = publisher or OutreachPublisher()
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
        self.logger.info("Starting outreach generation harness...")

        try:
            while not self._stop_event.is_set():
                # Check duration limit at the start of the batch
                if duration_seconds is not None:
                    elapsed = time.time() - start_time
                    if elapsed >= duration_seconds:
                        self.logger.info(f"Duration limit of {duration_seconds}s reached.")
                        break

                # Fetch a batch of prospect-research pairs
                pairs: List[Tuple[ProspectCandidate, ResearchPack]] = self.fetcher.fetch_batch(
                    batch_size=self.batch_size
                )

                if not pairs:
                    self.logger.debug("No pairs fetched in this batch, sleeping briefly.")
                    time.sleep(0.1)
                    continue

                self.logger.debug(f"Processing batch of {len(pairs)} prospect-research pairs")

                # Process each pair in the batch
                for prospect, research in pairs:
                    # Check for stop condition and duration before processing each pair
                    if self._stop_event.is_set():
                        break
                    if duration_seconds is not None:
                        elapsed = time.time() - start_time
                        if elapsed >= duration_seconds:
                            self.logger.info(f"Duration limit of {duration_seconds}s reached during batch processing.")
                            break

                    try:
                        # 1. Select modality
                        primary_modality, fallback_chain = self.modality_selector.select_modality(
                            prospect, research
                        )
                        self.logger.debug(
                            f"Selected modality {primary_modality} for prospect {prospect.prospect_id}"
                        )

                        # 2. Render prompt
                        prompt = self.prompt_renderer.render_prompt(
                            prospect, research, primary_modality
                        )
                        self.logger.debug(
                            f"Rendered prompt for prospect {prospect.prospect_id} (length: {len(prompt)} chars)"
                        )

                        # 3. Generate content from LLM
                        llm_output = self.llm_generator.generate(
                            prompt, primary_modality
                        )
                        self.logger.debug(
                            f"LLM generated output for prospect {prospect.prospect_id}"
                        )

                        # 4. Post-process and validate
                        outreach_draft = self.post_processor.process(
                            llm_output, prospect, research, primary_modality
                        )
                        self.logger.debug(
                            f"Generated outreach draft {outreach_draft.draft_id} for prospect {prospect.prospect_id}"
                        )

                        # 5. Publish the outreach draft
                        event_id = self.publisher.publish(outreach_draft)
                        self.logger.debug(
                            f"Published outreach draft {outreach_draft.draft_id} with event ID {event_id}"
                        )

                    except Exception as e:
                        self.logger.error(
                            f"Failed to process prospect {prospect.prospect_id}: {e}",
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
            self.logger.info("Outreach harness stopped.")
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
            "modality_selector": self.modality_selector.__class__.__name__,
            "prompt_renderer": self.prompt_renderer.__class__.__name__,
            "llm_generator": self.llm_generator.__class__.__name__,
            "post_processor": self.post_processor.__class__.__name__,
            "publisher": self.publisher.get_stats() if hasattr(self.publisher, 'get_stats') else {}
        }


# Example usage and simple test
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    harness = OutreachHarness()
    try:
        harness.start(duration_seconds=5)  # Run for 5 seconds
        while harness.is_running():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        harness.stop()
        print("Final status:", harness.get_status())