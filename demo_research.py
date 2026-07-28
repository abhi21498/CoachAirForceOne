import harnesses.research.harness as rh
import time

harness = rh.ResearchHarness()
try:
    harness.start(duration_seconds=2)
    while harness.is_running():
        time.sleep(0.5)
finally:
    harness.stop()
    print("Final status:", harness.get_status())