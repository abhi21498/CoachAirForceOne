"""
Demonstration script for the Human Review Harness.
Starts the harness for a short duration and shows that it processes outreach drafts
and publishes review decisions.
"""

import time
from harnesses.human_review.harness import HumanReviewHarness

def main():
    print("Creating Human Review Harness...")
    harness = HumanReviewHarness(batch_size=5)  # Use a small batch size for demo
    
    print("Starting harness for 3 seconds...")
    harness.start(duration_seconds=3.0)
    
    # Wait for the harness to finish
    while harness.is_running():
        time.sleep(0.2)
        print("  Harness is still running...")
    
    print("Harness has stopped.")
    
    # Show statistics
    status = harness.get_status()
    print("\nFinal status:")
    print(f"  Harness running: {status['harness']['running']}")
    print(f"  Thread alive: {status['harness']['thread_alive']}")
    print(f"  Fetcher: {status['fetcher']}")
    print(f"  Reviewer: {status['reviewer']}")
    print(f"  Governor: {status['governor']}")
    print(f"  Publisher stats: {status['publisher']}")
    
    # Also show that the publisher has some published count
    if isinstance(status['publisher'], dict) and 'published' in status['publisher']:
        print(f"  Number of review decisions published: {status['publisher']['published']}")
    
    print("\nDemo completed.")

if __name__ == "__main__":
    main()