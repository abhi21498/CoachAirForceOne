"""
Unknown Discovery Engine - Systematically discovers unknowns and converts them to known knowledge.
Operates on KK/KU/UK/UU classification framework.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
import time
import hashlib

from .models import (
    AnomalyRecord, MisfitEvent, UnverifiedAssumption, ScenarioHint,
    PrioritizedUnknown, InvestigationTicket, KnowledgeArtifact,
    InvestigationOutcome, generate_id, now_ms
)
from .event_bus import EventBus
from .models import generate_id, now_ms


class UnknownType(str, Enum):
    ANOMALY = "ANOMALY"
    MISFIT = "MISFIT"
    ASSUMPTION_GAP = "ASSUMPTION_GAP"
    SCENARIO = "SCENARIO"


class DiscoverySource(str, Enum):
    TELEMETRY = "TELEMETRY"
    LOGS = "LOGS"
    METRICS = "METRICS"
    HUMAN = "HUMAN"
    EXTERNAL = "EXTERNAL"
    MODEL = "MODEL"


class PrioritizationModel(str, Enum):
    SIMPLE = "SIMPLE"
    WEIGHTED = "WEIGHTED"
    ML_BASED = "ML_BASED"


@dataclass
class AnomalyDetector:
    """Interface for anomaly detection."""
    def detect(self, data: Any) -> List[Any]:
        raise NotImplementedError


class UnknownDiscoveryEngine:
    """
    Systematically discovers unknowns and converts them to known knowledge.
    Pipeline: Horizon Scan → Pattern Misfit → Assumption Gap → Scenario Enum →
    Prioritize → Ticket → Investigate → Learn → Feedback
    """
    
    def __init__(
        self,
        assumption_store: Any,
        evidence_log: Any,
        event_bus: Any,
        config: Optional[Dict[str, Any]] = None
    ):
        self.assumption_store = assumption_store
        self.evidence_log = evidence_log
        self.event_bus = event_bus
        self.config = config or {}
        
        self._lock = threading.RLock()
        
        # Storage
        self._anomalies: Dict[str, Any] = {}
        self._misfits: Dict[str, Any] = {}
        self._unverified_assumptions: Dict[str, Any] = {}
        self._scenario_hints: Dict[str, Any] = {}
        self._prioritized: Dict[str, Any] = {}
        self._tickets: Dict[str, Any] = {}
        self._investigations: Dict[str, Any] = {}
        self._knowledge_artifacts: Dict[str, Any] = {}
        
        # Detectors
        self._anomaly_detectors: Dict[str, AnomalyDetector] = {}
        self._baseline_models: Dict[str, Any] = {}  # For pattern misfit
        
        # Prioritization
        self.prioritization_model = self.config.get("prioritization_model", PrioritizationModel.WEIGHTED)
        
        # Thresholds
        self.anomaly_threshold = self.config.get("anomaly_threshold", 3.0)  # sigma
        self.misfit_threshold = self.config.get("misfit_threshold", 0.9)  # novelty score
        self.confidence_gap_threshold = self.config.get("confidence_gap_threshold", 0.5)
        self.priority_threshold = self.config.get("priority_threshold", 0.5)
        
        # Triage
        self.max_untriaged_hours = self.config.get("max_untriaged_hours", 24)
        self.triage_interval_ms = self.config.get("triage_interval_ms", 3600000)  # 1 hour
        
        # Register default detectors
        self._register_default_detectors()
    
    def _register_default_detectors(self) -> None:
        """Register built-in anomaly detectors."""
        self.register_detector("statistical", self._statistical_anomaly_detector)
        self.register_detector("rule_based", self._rule_based_anomaly_detector)
        self.register_detector("ml_based", self._ml_based_anomaly_detector)
    
    def register_detector(self, name: str, detector: Callable) -> None:
        with self._lock:
            self._anomaly_detectors[name] = detector
    
    def register_baseline_model(self, name: str, model: Any) -> None:
        """Register a baseline model for pattern misfit detection."""
        with self._lock:
            self._baseline_models[name] = model
    
    # ============================================================
    # 1. Horizon Scanning (Anomaly Detection)
    # ============================================================
    
    def ingest_telemetry(self, telemetry: Dict[str, Any]) -> List[Any]:
        """Ingest telemetry and detect anomalies."""
        anomalies = []
        
        for detector_name, detector in self._anomaly_detectors.items():
            try:
                detector_anomalies = detector(telemetry)
                for anomaly in detector_anomalies:
                    anomaly.detector = detector_name
                    self._store_anomaly(anomaly)
                    anomalies.append(anomaly)
            except Exception as e:
                # Log detector failure
                pass
        
        return anomalies
    
    def _statistical_anomaly_detector(self, data: Dict[str, Any]) -> List[Any]:
        """Simple statistical anomaly detection (z-score)."""
        anomalies = []
        
        # In production: maintain running mean/std per metric
        # For now, detect if value exceeds configured threshold
        for key, value in data.items():
            if isinstance(value, (int, float)) and key.endswith("_score"):
                if abs(value) > self.anomaly_threshold:
                    anomalies.append(AnomalyRecord(
                        anomaly_id=f"AN-{generate_id()}",
                        timestamp=now_ms(),
                        source=DiscoverySource.METRICS,
                        description=f"Statistical anomaly in {key}: {value} > {self.anomaly_threshold}σ",
                        metrics={"value": value, "threshold": self.anomaly_threshold, "z_score": abs(value)},
                    ))
        
        return anomalies
    
    def _rule_based_anomaly_detector(self, data: Dict[str, Any]) -> List[Any]:
        """Rule-based anomaly detection."""
        anomalies = []
        # Check for known bad patterns
        if "error" in str(data).lower():
            anomalies.append(AnomalyRecord(
                anomaly_id=f"AN-{generate_id()}",
                timestamp=now_ms(),
                source=DiscoverySource.LOGS,
                description=f"Error pattern detected in telemetry",
                metrics={"raw_data": str(data)[:200]},
            ))
        return anomalies
    
    def _ml_based_anomaly_detector(self, data: Dict[str, Any]) -> List[Any]:
        """ML-based anomaly detection using registered baseline models."""
        anomalies = []
        for model_name, model in self._baseline_models.items():
            try:
                # In production: model.predict(data) -> anomaly score
                # For now, return empty
                pass
            except Exception:
                pass
        return []
    
    def _store_anomaly(self, anomaly: Any) -> None:
        with self._lock:
            self._anomalies[anomaly.anomaly_id] = anomaly
    
    # ============================================================
    # 2. Pattern Misfit Analysis
    # ============================================================
    
    def analyze_pattern_misfit(self, anomaly: Any) -> Optional[Any]:
        """
        Analyze if anomaly represents a pattern misfit (novel behavior).
        Uses registered baseline models to compute novelty score.
        """
        if not self._baseline_models:
            return None
        
        best_novelty = 0.0
        best_model = None
        
        for model_name, model in self._baseline_models.items():
            try:
                # In production: model.compute_novelty(anomaly)
                # For now, return mock
                novelty = 0.5
                
                if novelty > best_novelty:
                    best_novelty = novelty
                    best_model = model_name
            except Exception:
                pass
        
        if best_novelty > self.misfit_threshold:
            misfit = MisfitEvent(
                misfit_id=f"MF-{generate_id()}",
                anomaly_id=anomaly.anomaly_id,
                model_used=best_model or "unknown",
                novelty_score=best_novelty,
                explanation=f"Anomaly lies outside {best_novelty*100:.1f}% confidence interval of learned patterns",
            )
            
            with self._lock:
                self._misfits[misfit.misfit_id] = misfit
            
            return misfit
        
        return None
    
    # ============================================================
    # 3. Assumption Gap Analysis
    # ============================================================
    
    def analyze_assumption_gaps(self) -> List[Any]:
        """Find assumptions that are unverified or contradicted by evidence."""
        gaps = []
        
        assumptions = self.assumption_store.get_assumptions({"status": "ACTIVE"})
        
        for assumption in assumptions:
            confidence = assumption.content.confidence
            if hasattr(confidence, 'value'):
                conf_val = {"HIGH": 0.9, "MEDIUM": 0.6, "LOW": 0.3}.get(confidence.value, 0.5)
            else:
                conf_val = 0.5
            
            # Check if evidence contradicts
            evidence = self.evidence_log.get_evidence_for(assumption.content.assumption_id)
            contradicting = [e for e in evidence if e.content.type in ["EXPERIMENT", "MEASUREMENT"]]
            
            if contradicting:
                # Confidence gap
                gap = UnverifiedAssumption(
                    gap_id=f"UG-{generate_id()}",
                    assumption_id=assumption.content.assumption_id,
                    statement=assumption.content.statement,
                    confidence_gap=max(0, conf_val - 0.2),  # Simplified
                    suggested_test=f"Run validation experiment for {assumption.content.assumption_id}",
                )
                gaps.append(gap)
                with self._lock:
                    self._unverified_assumptions[gap.gap_id] = gap
        
        return gaps
    
    # ============================================================
    # 4. Scenario Enumeration
    # ============================================================
    
    def enumerate_scenarios(self, context: Dict[str, Any]) -> List[Any]:
        """Generate plausible edge-case scenarios not covered by tests."""
        scenarios = []
        
        # Fault injection scenarios
        fault_scenarios = [
            ("sensor_dropout", "Sensor data dropout during high-G maneuver"),
            ("network_partition", "Network partition between harness and kernel"),
            ("clock_skew", "Clock skew > 1s between simulator and kernel"),
            ("model_drift", "LLM output drift due to prompt injection"),
            ("resource_exhaustion", "OOM kill during peak load"),
            ("schema_drift", "External API schema change without version bump"),
        ]
        
        for trigger, description in fault_scenarios:
            scenario = ScenarioHint(
                hint_id=f"SH-{generate_id()}",
                description=description,
                trigger_conditions=[trigger],
                estimated_impact={
                    "detection_difficulty": "HIGH",
                    "mission_risk": "MEDIUM",
                    "recovery_time": "UNKNOWN",
                },
            )
            scenarios.append(scenario)
            with self._lock:
                self._scenario_hints[scenario.hint_id] = scenario
        
        return scenarios
    
    # ============================================================
    # 5. Prioritization & Ranking
    # ============================================================
    
    def prioritize_unknowns(self) -> List[Any]:
        """Score and rank all discovered unknowns."""
        candidates = []
        
        # Anomalies
        for anomaly in self._anomalies.values():
            if anomaly.anomaly_id not in self._prioritized:
                candidates.append(PrioritizedUnknown(
                    unknown_id=f"PU-{generate_id()}",
                    source_type=UnknownType.ANOMALY,
                    source_id=anomaly.anomaly_id,
                    impact_score=self._estimate_impact(anomaly),
                    likelihood=self._estimate_likelihood(anomaly),
                    investigation_cost=self._estimate_cost(anomaly),
                    priority=0.0,
                ))
        
        # Misfits
        for misfit in self._misfits.values():
            if misfit.misfit_id not in self._prioritized:
                candidates.append(PrioritizedUnknown(
                    unknown_id=f"PU-{generate_id()}",
                    source_type=UnknownType.MISFIT,
                    source_id=misfit.misfit_id,
                    impact_score=self._estimate_impact(misfit),
                    likelihood=self._estimate_likelihood(misfit),
                    investigation_cost=self._estimate_cost(misfit),
                    priority=0.0,
                ))
        
        # Assumption gaps
        for gap in self._unverified_assumptions.values():
            if gap.gap_id not in self._prioritized:
                candidates.append(PrioritizedUnknown(
                    unknown_id=f"PU-{generate_id()}",
                    source_type=UnknownType.ASSUMPTION_GAP,
                    source_id=gap.gap_id,
                    impact_score=self._estimate_impact(gap),
                    likelihood=self._estimate_likelihood(gap),
                    investigation_cost=self._estimate_cost(gap),
                    priority=0.0,
                ))
        
        # Scenario hints
        for hint in self._scenario_hints.values():
            if hint.hint_id not in self._prioritized:
                candidates.append(PrioritizedUnknown(
                    unknown_id=f"PU-{generate_id()}",
                    source_type=UnknownType.SCENARIO,
                    source_id=hint.hint_id,
                    impact_score=self._estimate_impact(hint),
                    likelihood=self._estimate_likelihood(hint),
                    investigation_cost=self._estimate_cost(hint),
                    priority=0.0,
                ))
        
        # Score and rank
        for candidate in candidates:
            candidate.priority = self._score_priority(candidate)
        
        candidates.sort(key=lambda c: c.priority, reverse=True)
        
        with self._lock:
            for c in candidates:
                self._prioritized[c.unknown_id] = c
        
        return candidates
    
    def _estimate_impact(self, item: Any) -> float:
        """Estimate impact score (0-10)."""
        # Simplified: base on source type
        if isinstance(item, AnomalyRecord):
            return min(10, item.metrics.get("z_score", 1) * 2)
        elif isinstance(item, MisfitEvent):
            return item.novelty_score * 10
        elif isinstance(item, UnverifiedAssumption):
            return (1 - item.confidence_gap) * 10
        elif isinstance(item, ScenarioHint):
            return item.estimated_impact.get("mission_risk", 5)
        return 5.0
    
    def _estimate_likelihood(self, item: Any) -> float:
        """Estimate likelihood (0-1)."""
        if isinstance(item, AnomalyRecord):
            return min(1.0, item.metrics.get("z_score", 1) / 5)
        elif isinstance(item, MisfitEvent):
            return item.novelty_score
        elif isinstance(item, UnverifiedAssumption):
            return item.confidence_gap
        elif isinstance(item, ScenarioHint):
            return 0.3  # Scenarios are speculative
        return 0.5
    
    def _estimate_cost(self, item: Any) -> float:
        """Estimate investigation cost in person-days."""
        if isinstance(item, AnomalyRecord):
            return 2.0
        elif isinstance(item, MisfitEvent):
            return 3.0
        elif isinstance(item, UnverifiedAssumption):
            return 1.0
        elif isinstance(item, ScenarioHint):
            return 5.0
        return 3.0
    
    def _score_priority(self, candidate: Any) -> float:
        """Calculate priority score."""
        if self.prioritization_model == PrioritizationModel.WEIGHTED:
            return (candidate.impact_score * candidate.likelihood) / max(1, candidate.investigation_cost)
        elif self.prioritization_model == PrioritizationModel.SIMPLE:
            return candidate.impact_score * candidate.likelihood
        else:
            return candidate.priority
    
    # ============================================================
    # 6. Investigation Ticket Generation
    # ============================================================
    
    def generate_tickets(self, top_n: int = 5) -> List[Any]:
        """Generate investigation tickets for top-priority unknowns."""
        candidates = self.prioritize_unknowns()
        tickets = []
        
        for candidate in candidates[:top_n]:
            ticket = InvestigationTicket(
                ticket_id=f"IT-{generate_id()}",
                title=self._generate_ticket_title(candidate),
                description=self._generate_ticket_description(candidate),
                hypothesis=self._generate_hypothesis(candidate),
                success_criteria=self._generate_success_criteria(candidate),
                owner=self._assign_owner(candidate),
                due=now_ms() + int(candidate.investigation_cost * 24 * 3600 * 1000),
                type=self._determine_ticket_type(candidate),
            )
            
            with self._lock:
                self._tickets[ticket.ticket_id] = ticket
            
            tickets.append(ticket)
        
        return tickets
    
    def _generate_ticket_title(self, candidate: Any) -> str:
        source_map = {
            UnknownType.ANOMALY: "Investigate anomaly",
            UnknownType.MISFIT: "Investigate pattern misfit",
            UnknownType.ASSUMPTION_GAP: "Validate assumption",
            UnknownType.SCENARIO: "Analyze scenario",
        }
        return f"{source_map.get(candidate.source_type, 'Investigate')}: {candidate.source_id}"
    
    def _generate_ticket_description(self, candidate: Any) -> str:
        source_map = {
            UnknownType.ANOMALY: "Anomaly detected in telemetry",
            UnknownType.MISFIT: "Pattern misfit - novel behavior",
            UnknownType.ASSUMPTION_GAP: "Assumption confidence gap",
            UnknownType.SCENARIO: "Unexplored scenario",
        }
        return f"{source_map.get(candidate.source_type, 'Unknown')}: {candidate.source_id}"
    
    def _generate_hypothesis(self, candidate: Any) -> str:
        return f"The observed {candidate.source_type.lower()} indicates a gap in our understanding that requires investigation."
    
    def _generate_success_criteria(self, candidate: Any) -> List[str]:
        return [
            "Identify root cause with ≥80% confidence",
            "Propose mitigation or assumption update",
            "Update relevant assumption/evidence records",
        ]
    
    def _assign_owner(self, candidate: Any) -> str:
        owners = {
            UnknownType.ANOMALY: "Signal Monitoring Team",
            UnknownType.MISFIT: "Data Science Team",
            UnknownType.ASSUMPTION_GAP: "Assumption Owner",
            UnknownType.SCENARIO: "Architecture Team",
        }
        return owners.get(candidate.source_type, "Engineering")
    
    def _determine_ticket_type(self, candidate: Any) -> str:
        return "SPIKE"
    
    # ============================================================
    # 7. Investigation Execution & Learning Capture
    # ============================================================
    
    def start_investigation(self, ticket_id: str) -> Any:
        """Mark ticket as in progress and create investigation context."""
        ticket = self._tickets.get(ticket_id)
        if not ticket:
            raise ValueError(f"Ticket {ticket_id} not found")
        
        investigation = InvestigationOutcome(
            outcome_id=f"IO-{generate_id()}",
            ticket_id=ticket_id,
            outcome="IN_PROGRESS",
            finding="",
            artifact_type="",
            content={},
            evidence_refs=[],
        )
        
        with self._lock:
            self._investigations[ticket_id] = investigation
        
        return investigation
    
    def complete_investigation(
        self,
        ticket_id: str,
        outcome: str,  # CONFIRMED, REFUTED, INCONCLUSIVE
        finding: str,
        artifact_type: str,  # NEW_ASSUMPTION, UPDATED_ASSUMPTION, EVIDENCE_ENTRY, MODEL_UPDATE, SOP_CHANGE
        content: Dict[str, Any],
        evidence_refs: List[str]
    ) -> Any:
        """Complete investigation and create knowledge artifact."""
        investigation = self._investigations.get(ticket_id)
        if not investigation:
            raise ValueError(f"No investigation for ticket {ticket_id}")
        
        investigation.outcome = outcome
        investigation.finding = finding
        investigation.artifact_type = artifact_type
        investigation.content = content
        investigation.evidence_refs = evidence_refs
        
        # Create knowledge artifact
        artifact = KnowledgeArtifact(
            artifact_id=f"KA-{generate_id()}",
            source_investigation=ticket_id,
            outcome=outcome,
            finding=finding,
            artifact_type=artifact_type,
            content=content,
            evidence_refs=evidence_refs,
        )
        
        with self._lock:
            self._knowledge_artifacts[artifact.artifact_id] = artifact
        
        # Process artifact based on type
        self._process_artifact(artifact)
        
        return artifact
    
    def _process_artifact(self, artifact: Any) -> None:
        """Route knowledge artifact to appropriate store."""
        content = artifact.content
        
        if artifact.artifact_type == "NEW_ASSUMPTION":
            self.assumption_store.add_assumption(
                statement=content.get("statement", ""),
                category=content.get("category", "TECHNICAL"),
                confidence=content.get("confidence", 0.5),
                evidence_refs=artifact.evidence_refs,
                owner=content.get("owner", "Unknown"),
                verification_method=content.get("verification_method", "TBD"),
                risk_if_wrong=content.get("risk_if_wrong", "MEDIUM"),
            )
        
        elif artifact.artifact_type == "EVIDENCE_ENTRY":
            self.evidence_log.log_evidence(
                type=content.get("type", "EXPERIMENT"),
                title=content.get("title", artifact.finding),
                description=artifact.finding,
                supports=content.get("supports", []),
                confidence_weight=content.get("confidence", 0.8),
                source=artifact.source_investigation,
                artifacts=artifact.evidence_refs,
            )
        
        # Add to evidence log
        self.evidence_log.log_evidence(
            type="EXPERIMENT",
            title=f"Investigation: {artifact.artifact_id}",
            description=artifact.finding,
            supports=[artifact.source_investigation],
            confidence_weight=0.8,
            source="UNKNOWN_DISCOVERY",
            artifacts=artifact.evidence_refs,
        )
    
    # ============================================================
    # 8. Feedback Loop
    # ============================================================
    
    def run_triage_cycle(self) -> Dict[str, Any]:
        """Run one triage cycle: detect → prioritize → ticket."""
        # 1. Detect anomalies from recent telemetry
        # (Would pull from event bus in production)
        
        # 2. Prioritize
        candidates = self.prioritize_unknowns()
        
        # 3. Generate tickets for top candidates
        tickets = self.generate_tickets(top_n=3)
        
        # 4. Check for stale untriaged items
        stale = self._find_stale_items()
        
        return {
            "candidates_found": len(candidates),
            "tickets_generated": len(tickets),
            "stale_items": len(stale),
            "timestamp": now_ms(),
        }
    
    def _find_stale_items(self) -> List[Any]:
        """Find items untriaged for > max_untriaged_hours."""
        cutoff = now_ms() - (self.max_untriaged_hours * 3600 * 1000)
        stale = []
        
        with self._lock:
            for item in list(self._anomalies.values()) + list(self._misfits.values()):
                if item.timestamp < cutoff and item.anomaly_id not in self._prioritized:
                    stale.append(item)
        
        return stale
    
    # ============================================================
    # Query Methods
    # ============================================================
    
    def get_anomaly(self, anomaly_id: str) -> Optional[Any]:
        with self._lock:
            return self._anomalies.get(anomaly_id)
    
    def get_misfit(self, misfit_id: str) -> Optional[Any]:
        with self._lock:
            return self._misfits.get(misfit_id)
    
    def get_ticket(self, ticket_id: str) -> Optional[Any]:
        with self._lock:
            return self._tickets.get(ticket_id)
    
    def get_all_tickets(self) -> List[Any]:
        with self._lock:
            return list(self._tickets.values())
    
    def get_prioritized(self) -> List[Any]:
        with self._lock:
            return list(self._prioritized.values())
    
    def get_knowledge_artifacts(self) -> List[Any]:
        with self._lock:
            return list(self._knowledge_artifacts.values())
    
    def get_metrics(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "anomalies_detected": len(self._anomalies),
                "misfits_found": len(self._misfits),
                "assumption_gaps": len(self._unverified_assumptions),
                "scenarios_enumerated": len(self._scenario_hints),
                "prioritized_unknowns": len(self._prioritized),
                "tickets_created": len(self._tickets),
                "investigations_active": len([i for i in self._investigations.values() if i.outcome == "IN_PROGRESS"]),
                "investigations_completed": len([i for i in self._investigations.values() if i.outcome in ["CONFIRMED", "REFUTED"]]),
                "knowledge_artifacts": len(self._knowledge_artifacts),
                "untriaged_stale": len(self._find_stale_items()),
            }
    
    def close(self) -> None:
        pass
    
    def __enter__(self) -> "UnknownDiscoveryEngine":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        pass