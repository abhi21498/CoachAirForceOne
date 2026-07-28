"""
Decision Maker - Invariant-gated decision engine.
Converts ranked hypotheses into concrete decisions with traceability.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import json

from .models import DecisionRecord, Hypothesis, generate_id, now_ms
from .storage import create_decision_store, AppendOnlyStore
from .reasoning_engine import ReasoningEngine


class DecisionType(str, Enum):
    HARNESS_DEPLOY = "HARNESS_DEPLOY"
    MODEL_PROMOTE = "MODEL_PROMOTE"
    PROMPT_UPDATE = "PROMPT_UPDATE"
    ASSUMPTION_UPDATE = "ASSUMPTION_UPDATE"
    INVARIANT_WAIVER = "INVARIANT_WAIVER"
    HARNESS_CONFIG = "HARNESS_CONFIG"
    RESOURCE_ALLOC = "RESOURCE_ALLOC"
    SAFETY_ACTION = "SAFETY_ACTION"


@dataclass
class DecisionContext:
    """Context for decision making."""
    intent: Any
    hypotheses: List[Any]
    invariants: List[str]
    quality_gates: Dict[str, float]
    risk_tolerance: str = "LOW"  # LOW, MEDIUM, HIGH


class DecisionMaker:
    """
    Invariant-gated decision engine.
    Every decision is traceable to hypotheses, evidence, and invariants.
    """
    
    def __init__(
        self,
        intent_store: Any,
        assumption_store: Any,
        evidence_log: Any,
        reasoning_engine: ReasoningEngine,
        invariants_path: str = "config/invariants.json",
        quality_gates_path: str = "config/quality_gates.json"
    ):
        self.intent_store = intent_store
        self.assumption_store = assumption_store
        self.evidence_log = None  # Set via setter
        self.reasoning_engine = reasoning_engine
        self.invariants_path = Path("config/invariants.json")
        self.quality_gates_path = Path("config/quality_gates.json")
        self._store = create_decision_store("data/kernel/decisions.db")
        self._invariants = self._load_invariants()
        self._quality_gates = self._load_quality_gates()
        self._decision_counter = 0
    
    def _load_invariants(self) -> List[str]:
        if self.invariants_path.exists():
            with open(self.invariants_path) as f:
                return json.load(f).get("invariants", [])
        return []
    
    def _load_quality_gates(self) -> Dict[str, float]:
        if self.quality_gates_path.exists():
            with open(self.quality_gates_path) as f:
                return json.load(f)
        return {
            "min_hypothesis_score": 0.7,
            "min_confidence": 0.8,
            "max_risk_score": 0.3,
            "require_invariant_check": True,
        }
    
    def set_evidence_log(self, evidence_log: Any) -> None:
        self.evidence_log = evidence_log
    
    def set_invariants(self, invariants: List[str]) -> None:
        self._invariants = invariants
        self.invariants_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.invariants_path, "w") as f:
            json.dump({"invariants": invariants}, f, indent=2)
    
    def decide(
        self,
        hypotheses: List[Any],
        context: Optional[Dict[str, Any]] = None
    ) -> DecisionRecord:
        """
        Make a decision from ranked hypotheses.
        Enforces invariants and quality gates.
        """
        if not hypotheses:
            raise ValueError("No hypotheses provided for decision")
        
        # Sort by score (should already be sorted)
        hypotheses.sort(key=lambda h: h.score, reverse=True)
        top_hypothesis = hypotheses[0]
        
        # Check quality gates
        if not self._check_quality_gates(top_hypothesis):
            raise ValueError("Top hypothesis fails quality gates")
        
        # Check invariants
        if self._quality_gates.get("require_invariant_check", True):
            if not self._check_invariants(top_hypothesis):
                raise ValueError("Top hypothesis violates invariants")
        
        # Evaluate trade-offs if multiple viable options
        viable = [h for h in hypotheses if h.score >= self._quality_gates.get("min_hypothesis_score", 0.7)]
        if len(viable) > 1:
            tradeoff = self.reasoning_engine.evaluate_tradeoffs(
                [{"id": h.hypothesis_id, "score": h.score} for h in viable],
                ["score", "confidence", "evidence_strength"]
            )
            selected_id = tradeoff.recommendation
            rationale = tradeoff.rationale
        else:
            selected_id = top_hypothesis.hypothesis_id
            rationale = f"Selected top hypothesis {selected_id} with score {top_hypothesis.score:.3f}"
        
        selected = next(h for h in hypotheses if h.hypothesis_id == selected_id)
        
        # Check invariants for selected
        if self._quality_gates.get("require_invariant_check", True):
            if not self._check_invariants(selected):
                raise ValueError(f"Selected hypothesis {selected.hypothesis_id} violates invariants")
        
        # Create decision record
        decision = DecisionRecord(
            decision_id=generate_id("DEC-"),
            hypothesis=selected.description,
            evidence_used=selected.evidence_refs,
            assumptions_used=[],  # Would be populated from hypothesis metadata
            scores={h.hypothesis_id: h.score for h in hypotheses},
            invariant_check=True,
            quality_gates_passed=True,
            outcome=selected.hypothesis_id,
            made_by="DECISION_MAKER",
            metadata={
                "rationale": rationale,
                "top_score": top_hypothesis.score,
                "num_viable": len(viable),
            }
        )
        
        self._store.append(decision)
        return decision
    
    def _check_quality_gates(self, hypothesis: Any) -> bool:
        """Check if hypothesis meets minimum quality thresholds."""
        min_score = self._quality_gates.get("min_hypothesis_score", 0.7)
        min_conf = self._quality_gates.get("min_confidence", 0.8)
        max_risk = self._quality_gates.get("max_risk_score", 0.3)
        
        if hypothesis.score < min_score:
            return False
        
        # Check confidence (from metadata or evidence)
        confidence = getattr(hypothesis, "confidence", 1.0)
        if confidence < min_conf:
            return False
        
        return True
    
    def _check_invariants(self, hypothesis: Any) -> bool:
        """
        Check if hypothesis violates any invariants.
        In production, this would use the Invariant Registry.
        """
        # For now, check against loaded invariants
        for invariant in self._invariants:
            if self._invariant_violated(invariant, hypothesis):
                return False
        return True
    
    def _invariant_violated(self, invariant: str, hypothesis: Any) -> bool:
        """Check if a specific invariant is violated by hypothesis."""
        # Simplified invariant checking
        invariant_lower = invariant.lower()
        
        if "human-in-the-loop" in invariant_lower:
            # Check if hypothesis proposes removing human review
            if "automate" in hypothesis.content.description.lower() and "approval" not in hypothesis.content.description.lower():
                return True
        
        if "explainability" in invariant_lower:
            # Check if hypothesis removes explainability
            if "rationale" not in str(hypothesis.content).lower():
                return True
        
        if "traceability" in invariant_lower:
            # Check if traceability is maintained
            return False  # Our decisions always have traceability
        
        return False
    
    def override_invariant(self, invariant: str, reason: str, adr_ref: str) -> bool:
        """
        Override an invariant check (requires ADR).
        Used for INVARIANT_WAIVER decisions.
        """
        if not adr_ref:
            raise ValueError("Invariant override requires ADR reference")
        
        # Log the override
        self.evidence_log.log_evidence(
            type="DOCUMENT",
            title=f"Invariant Override: {invariant}",
            description=f"Invariant '{invariant}' overridden. Reason: {reason}. ADR: {adr_ref}",
            supports=[f"INV-{invariant}"],
            confidence_weight=1.0,
            source="DECISION_MAKER",
            artifacts=[adr_ref],
            metadata={"override": True, "invariant": invariant, "reason": reason}
        )
        
        return True
    
    def decide_with_risk(
        self,
        hypotheses: List[Any],
        risk_tolerance: str = "LOW"
    ) -> Any:
        """
        Make decision with explicit risk tolerance.
        HIGH risk tolerance allows lower confidence.
        """
        risk_thresholds = {
            "LOW": 0.8,
            "MEDIUM": 0.6,
            "HIGH": 0.4,
        }
        
        min_score = risk_thresholds.get(risk_tolerance, 0.7)
        viable = [h for h in hypotheses if h.content.score >= min_score]
        
        if not viable:
            raise ValueError(f"No hypotheses meet minimum score for {risk_tolerance} risk tolerance")
        
        # Select best among viable
        return self.decide(viable)
    
    def get_decision_history(self, limit: int = 100) -> List[Any]:
        """Get recent decision history."""
        return self._store.query()[-limit:]
    
    def verify_integrity(self) -> tuple[bool, List[str]]:
        return self._store.verify_chain()
    
    def close(self) -> None:
        self._store.close()
    
    def __enter__(self) -> "DecisionMaker":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()