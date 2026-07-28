"""
Demonstration script for the Outreach Generation Harness.
Starts the harness for a short duration and shows that it processes prospect-research pairs
and publishes outreach drafts.
"""

import time
from harnesses.outreach_generation.harness import OutreachHarness

def main():
    print("Creating Outreach Generation Harness...")
    harness = OutreachHarness(batch_size=5)  # Use a small batch size for demo
    
    print("Starting harness for 2 seconds...")
    harness.start(duration_seconds=2.0)
    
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
    print(f"  Modality selector: {status['modality_selector']}")
    print(f"  Publisher stats: {status['publisher']}")
    
    # Also show that the publisher has some published count
    if isinstance(status['publisher'], dict) and 'published' in status['publisher']:
        print(f"  Number of outreach drafts published: {status['publisher']['published']}")
    
    print("\nDemo completed.")

if __name__ == "__main__":
    main()