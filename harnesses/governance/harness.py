"""Governance Harness - Main orchestrator for policy enforcement."""

from __future__ import annotations

import threading
import time
from typing import Any, Dict, List, Optional

from kernel.event_bus import EventBus
from harnesses.governance.fetcher import GovernanceFetcher, ValidationTarget
from harnesses.governance.engine import PolicyEngine, ValidationResult
from harnesses.governance.publisher import GovernancePublisher
from harnesses.governance.detectors.pii import PIIDetector
from harnesses.governance.detectors.classification import ClassificationEnforcer
from harnesses.governance.detectors.toxicity import ToxicityScanner
from harnesses.governance.detectors.rate_limiter import RateLimiter
from harnesses.governance.detectors.content import ContentPolicy


class GovernanceHarness:
    """
    Main Governance Harness orchestrator.
    
    Coordinates:
    - Fetcher: Pulls validation targets from event bus
    - Policy Engine: Runs all detectors
    - Publisher: Emits GovernanceAction events
    
    Runs as a background thread processing batches of validation targets.
    """

    def __init__(
        self,
        event_bus: Optional[EventBus] = None,
        batch_size: int = 10,
        poll_interval_seconds: float = 1.0,
        config: Optional[Dict[str, Any]] = None,
    ):
        self._event_bus = event_bus or EventBus()
        self.batch_size = batch_size
        self.poll_interval = poll_interval_seconds
        self.config = config or {}
        
        # Initialize components
        self.fetcher = GovernanceFetcher(event_bus=self._event_bus)
        self.policy_engine = PolicyEngine(config=self.config.get("policy_engine", {}))
        self.publisher = GovernancePublisher(event_bus=self._event_bus)
        
        # Initialize detectors
        self._init_detectors()
        
        # Runtime state
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._stats = {
            "batches_processed": 0,
            "targets_validated": 0,
            "allowed": 0,
            "blocked": 0,
            "quarantined": 0,
            "escalated": 0,
            "errors": 0,
            "start_time": 0,
            "last_run_time": 0,
        }
        self._lock = threading.RLock()

    def _init_detectors(self) -> None:
        """Initialize and register all detectors with the policy engine."""
        detector_configs = self.config.get("detectors", {})
        
        # PII Detector
        pii_detector = PIIDetector(detector_configs.get("pii", {}))
        self.policy_engine.register_detector(pii_detector)
        
        # Classification Enforcer
        class_detector = ClassificationEnforcer(detector_configs.get("classification", {}))
        self.policy_engine.register_detector(class_detector)
        
        # Toxicity/Bias Scanner
        tox_detector = ToxicityScanner(detector_configs.get("toxicity", {}))
        self.policy_engine.register_detector(tox_detector)
        
        # Rate Limiter
        rate_detector = RateLimiter(detector_configs.get("rate_limiter", {}))
        self.policy_engine.register_detector(rate_detector)
        
        # Content Policy
        content_detector = ContentPolicy(detector_configs.get("content", {}))
        self.policy_engine.register_detector(content_detector)

    def start(self, duration_seconds: Optional[float] = None) -> None:
        """
        Start the governance harness processing loop.
        
        Args:
            duration_seconds: If provided, run for this duration then stop.
        """
        with self._lock:
            if self._thread and self._thread.is_alive():
                raise RuntimeError("Harness already running")
            
            self._stop_event.clear()
            self._stats["start_time"] = time.time()
            self._thread = threading.Thread(
                target=self._run_loop,
                args=(duration_seconds,),
                daemon=True,
                name="GovernanceHarness",
            )
            self._thread.start()
            
            # Start fetcher
            self.fetcher.start()

    def stop(self) -> None:
        """Signal the harness to stop and wait for completion."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=10.0)
        self.fetcher.stop()

    def is_running(self) -> bool:
        """Check if harness is currently running."""
        return self._thread is not None and self._thread.is_alive()

    def _run_loop(self, duration_seconds: Optional[float]) -> None:
        """Main processing loop."""
        start_time = time.time()
        
        while not self._stop_event.is_set():
            # Check duration limit
            if duration_seconds and (time.time() - start_time) >= duration_seconds:
                break
            
            try:
                self._process_batch()
                self._stats["batches_processed"] += 1
                self._stats["last_run_time"] = time.time()
            except Exception as e:
                self._stats["errors"] += 1
                print(f"[GovernanceHarness] Error in processing loop: {e}")
            
            # Wait for next poll interval
            self._stop_event.wait(self.poll_interval)
        
        # Final batch processing
        try:
            self._process_batch()
        except Exception as e:
            print(f"[GovernanceHarness] Error in final batch: {e}")

    def _process_batch(self) -> None:
        """Process a single batch of validation targets."""
        targets = self.fetcher.fetch_batch(self.batch_size)
        
        if not targets:
            return
        
        for target in targets:
            try:
                # Validate against all policies
                result = self.policy_engine.validate(target)
                
                # Update stats
                with self._lock:
                    self._stats["targets_validated"] += 1
                    decision_key = result.decision.value.lower()
                    # Map decision values to stats keys
                    decision_map = {
                        "allow": "allowed",
                        "block": "blocked",
                        "quarantine": "quarantined",
                        "escalate": "escalated",
                    }
                    self._stats[decision_map.get(decision_key, decision_key)] += 1
                
                # Publish result
                self.publisher.publish(target, result)
                
            except Exception as e:
                with self._lock:
                    self._stats["errors"] += 1
                print(f"[GovernanceHarness] Error processing target {target.target_id}: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """Get combined statistics from all components."""
        with self._lock:
            stats = self._stats.copy()
        
        stats["fetcher"] = self.fetcher.get_stats()
        stats["policy_engine"] = self.policy_engine.get_stats()
        stats["publisher"] = self.publisher.get_stats()
        
        return stats

    def get_audit_log(self, since: Optional[int] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Get audit log from policy engine."""
        return self.policy_engine.get_audit_log(since, limit)

    def verify_audit_chain(self) -> bool:
        """Verify audit hash chain integrity."""
        return self.policy_engine.verify_audit_chain()

    def reload_config(self, config: Dict[str, Any]) -> None:
        """Hot-reload configuration for all components."""
        self.config = config
        self.policy_engine.reload_config(config.get("policy_engine", {}))
        # Detectors will reload via policy_engine

    def add_custom_detector(self, detector) -> None:
        """Add a custom detector to the policy engine."""
        self.policy_engine.register_detector(detector)

    def remove_detector(self, policy_id: str) -> bool:
        """Remove a detector by policy ID."""
        return self.policy_engine.unregister_detector(policy_id)

    def __enter__(self) -> "GovernanceHarness":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()


# Convenience function for quick testing
def run_governance_harness_demo(
    duration_seconds: float = 5.0,
    batch_size: int = 5,
) -> Dict[str, Any]:
    """
    Run a demo of the governance harness with simulated events.
    
    Returns statistics from the run.
    """
    from kernel.event_bus import EventBus
    from kernel.models import OutreachDraft, Modality
    
    event_bus = EventBus()
    harness = GovernanceHarness(
        event_bus=event_bus,
        batch_size=batch_size,
        poll_interval_seconds=0.5,
    )
    
    harness.start(duration_seconds=duration_seconds)
    
    # Wait for harness to start
    time.sleep(0.5)
    
    # Publish some test outreach drafts
    for i in range(10):
        draft = OutreachDraft(
            draft_id=f"draft-{i:04d}",
            prospect_id=f"prospect-{i//3:03d}",
            modality=Modality.TEXT,
            content={"text": f"This is coaching draft {i} with some content. Trust me, always follow these steps."},
            rationale="Test draft",
            evidence_refs=["ref-1", "ref-2"],
            confidence=0.8,
            suggested_delivery_time=int(time.time() * 1000) + 3600000,
        )
        event_bus.publish("coach.outreach.draft", draft.model_dump(), "test")
        time.sleep(0.1)
    
    # Wait for processing
    time.sleep(duration_seconds + 1.0)
    
    harness.stop()
    
    return harness.get_stats()