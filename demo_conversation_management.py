"""
Demonstration script for the Conversation Management Harness.
Starts the harness for a short duration and shows that it processes approved decisions,
creates threads, delivers them, acknowledges, and manages actions.
"""

import time
from harnesses.conversation_management.harness import ConversationHarness

def main():
    print("Creating Conversation Management Harness...")
    harness = ConversationHarness(batch_size=3)  # Small batch size for demo
    
    print("Starting harness for 8 seconds...")
    harness.start(duration_seconds=8.0)
    
    # Wait for the harness to finish
    while harness.is_running():
        time.sleep(0.5)
        print("  Harness is still running...")
    
    print("Harness has stopped.")
    
    # Show statistics
    status = harness.get_status()
    print("\nFinal status:")
    print(f"  Harness running: {status['harness']['running']}")
    print(f"  Thread alive: {status['harness']['thread_alive']}")
    print(f"  Active threads: {status['harness']['active_threads']}")
    print(f"  Fetcher: {status['fetcher']}")
    print(f"  Factory: {status['factory']}")
    print(f"  Delivery manager: {status['delivery_manager']}")
    print(f"  Action manager: {status['action_manager']}")
    print(f"  QA manager: {status['qa_manager']}")
    print(f"  Publisher stats: {status['publisher']}")
    
    print("\nDemo completed.")

if __name__ == "__main__":
    main()