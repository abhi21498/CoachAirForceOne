"""
Demonstration script for the Feedback/Learning Harness.
Starts the harness for a short duration and shows that it processes
thread.closed events, computes rewards, and publishes learning events.
"""

import time
from harnesses.feedback_learning.harness import FeedbackLearningHarness


def main():
    print("Starting Feedback/Learning Harness demo...")
    # Create harness with small batch and frequent evaluation for demo
    harness = FeedbackLearningHarness(
        batch_size=5,
        eval_interval_seconds=0.5,
        reward_threshold=0.3,  # low threshold to trigger easily
    )
    try:
        # Run for 5 seconds
        harness.start(duration_seconds=5.0)
        print("Harness started. Waiting for completion...")
        # Wait for the harness to finish (it will stop after duration)
        while harness.is_alive():
            time.sleep(0.2)
            print(".", end("", flush=True))
        print("\nHarness stopped.")
    except KeyboardInterrupt:
        print("\nInterrupted! Stopping harness...")
        harness.stop()
    finally:
        # Ensure cleanup
        if harness.is_alive():
            harness.stop()
        print("Demo finished.")


if __name__ == "__main__":
    main()