"""
Reasoning Engine - Symbolic and probabilistic reasoning over context.
Generates hypotheses, evaluates trade-offs, supports decision making.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import json

from .models import Hypothesis, generate_id, now_ms
from .intent_store import IntentStore
from .assumption_store import AssumptionStore
from .evidence_log import EvidenceLog


class ReasoningMode(str, Enum):
    SYMBOLIC = "SYMBOLIC"
    PROBABILISTIC = "PROBABILISTIC"
    HYBRID = "HYBRID"


@dataclass
class ReasoningContext:
    """Context for a reasoning session."""
    intent: Any
    assumptions: List[Any]
    evidence: List[Any]
    constraints: List[str]
    mode: ReasoningMode = ReasoningMode.HYBRID


@dataclass
class TradeoffAnalysis:
    """Result of trade-off evaluation."""
    criteria: Dict[str, float]
    scores: Dict[str, Dict[str, float]]
    recommendation: str
    rationale: str


class ReasoningEngine:
    """
    Core reasoning engine for hypothesis generation and trade-off analysis.
    Supports symbolic rules and probabilistic inference.
    """
    
    def __init__(
        self,
        intent_store: IntentStore,
        assumption_store: Any,
        evidence_log: EvidenceLog,
        rules_path: str = "config/reasoning_rules.json"
    ):
        self.intent_store = intent_store
        self.assumption_store = assumption_store
        self.evidence_log = evidence_log
        self.rules_path = Path(rules_path)
        self.rules_path.parent.mkdir(parents=True, exist_ok=True)
        self._rules = self._load_rules()
        self._hypothesis_counter = 0
    
    def _load_rules(self) -> Dict[str, Any]:
        if self.rules_path.exists():
            with open(self.rules_path) as f:
                return json.load(f)
        return {"symbolic": [], "probabilistic": {}}
    
    def save_rules(self) -> None:
        with open(self.rules_path, "w") as f:
            json.dump(self._rules, f, indent=2)
    
    def infer(self, context: ReasoningContext) -> List[Any]:
        """
        Generate hypotheses from context using symbolic and probabilistic reasoning.
        """
        hypotheses = []
        
        # Symbolic: Apply rule-based inference
        symbolic_hypotheses = self._symbolic_inference(context)
        hypotheses.extend(symbolic_hypotheses)
        
        # Probabilistic: Bayesian update from evidence
        prob_hypotheses = self._probabilistic_inference(context)
        hypotheses.extend(prob_hypotheses)
        
        # Rank by combined score
        hypotheses.sort(key=lambda h: h.content.score, reverse=True)
        
        return hypotheses
    
    def _symbolic_inference(self, context: ReasoningContext) -> List[Any]:
        """Apply symbolic rules to generate hypotheses."""
        hypotheses = []
        
        for rule in self._rules.get("symbolic", []):
            if self._rule_matches(rule, context):
                hypothesis = Hypothesis(
                    hypothesis_id=f"HYP-{generate_id()}",
                    description=rule["conclusion"],
                    premises=[rule["name"]],
                    evidence_refs=[],
                    score=rule.get("weight", 0.8),
                    metadata={"rule": rule["name"], "type": "symbolic"}
                )
                hypotheses.append(hypothesis)
        
        return hypotheses
    
    def _probabilistic_inference(self, context: ReasoningContext) -> List[Any]:
        """Generate hypotheses using probabilistic reasoning over evidence."""
        hypotheses = []
        
        # Simple Bayesian update: P(H|E) = P(E|H) * P(H) / P(E)
        # Here we use evidence weights as likelihood proxies
        
        for evidence in context.evidence:
            weight = evidence.content.confidence_weight
            for target in evidence.content.supports:
                # Create hypothesis that target is true given this evidence
                hypothesis = Hypothesis(
                    hypothesis_id=f"HYP-{generate_id()}",
                    description=f"Evidence {evidence.content.evidence_id} supports {target}",
                    premises=[f"EV-{evidence.content.evidence_id}"],
                    evidence_refs=[evidence.content.evidence_id],
                    score=weight * 0.7,  # Base probability
                    metadata={"type": "probabilistic", "evidence": evidence.content.evidence_id}
                )
                hypotheses.append(hypothesis)
        
        return hypotheses
    
    def _rule_matches(self, rule: Dict[str, Any], context: ReasoningContext) -> bool:
        """Check if a symbolic rule's conditions are satisfied."""
        for condition in rule.get("conditions", []):
            if not self._evaluate_condition(condition, context):
                return False
        return True
    
    def _evaluate_condition(self, condition: Dict[str, Any], context: ReasoningContext) -> bool:
        """Evaluate a single condition against context."""
        cond_type = condition.get("type")
        
        if cond_type == "assumption_confidence":
            assumption_id = condition.get("assumption_id")
            min_conf = condition.get("min_confidence", "HIGH")
            assumption = self.assumption_store.get_assumption(condition.get("assumption_id", ""))
            if not assumption:
                return False
            # Simplified confidence comparison
            conf_order = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}
            return conf_order.get(assumption.content.confidence.value, 0) >= conf_order.get(min_conf, 0)
        
        elif cond_type == "evidence_exists":
            target = condition.get("supports")
            evidence = self.intent_store.evidence_log.get_evidence_for(condition.get("target", ""))
            return len(evidence) > 0
        
        elif cond_type == "invariant_satisfied":
            # Check if invariant is satisfied
            return True  # Simplified
        
        return False
    
    def evaluate(self, hypothesis: Any) -> float:
        """
        Evaluate a hypothesis against current evidence and assumptions.
        Returns updated score (0.0 - 1.0).
        """
        # Combine symbolic and probabilistic scores
        base_score = hypothesis.content.score
        
        # Adjust based on supporting evidence
        evidence_boost = 0.0
        for ev_id in hypothesis.content.evidence_refs:
            evidence = self.evidence_log.get_evidence(ev_id)
            if evidence:
                evidence_boost += evidence.content.confidence_weight * 0.1
        
        # Penalize if contradicts high-confidence assumptions
        penalty = 0.0
        for assumption in self.assumption_store.get_assumptions():
            if assumption.content.status == "VIOLATED":
                penalty += 0.3
        
        final_score = min(1.0, max(0.0, base_score + evidence_boost - penalty))
        return final_score
    
    def evaluate_tradeoffs(self, options: List[Dict[str, Any]], criteria: List[str]) -> TradeoffAnalysis:
        """
        Evaluate trade-offs between options across multiple criteria.
        Uses weighted scoring.
        """
        scores = {}
        weights = {c: 1.0 / len(criteria) for c in criteria}  # Equal weights by default
        
        for option in options:
            opt_scores = {}
            for criterion in criteria:
                opt_scores[criterion] = option.get(criterion, 0.0)
            scores[option["id"]] = opt_scores
        
        # Calculate weighted totals
        totals = {}
        for opt_id, opt_scores in scores.items():
            totals[opt_id] = sum(opt_scores[c] * weights[c] for c in criteria)
        
        best_id = max(totals, key=totals.get)
        
        return TradeoffAnalysis(
            criteria={c: weights[c] for c in criteria},
            scores=scores,
            recommendation=best_id,
            rationale=f"Option {best_id} scored highest on weighted criteria: {totals}"
        )
    
    def add_symbolic_rule(
        self,
        name: str,
        conditions: List[Dict[str, Any]],
        conclusion: str,
        weight: float = 0.8
    ) -> None:
        """Add a symbolic inference rule."""
        self._rules["symbolic"].append({
            "name": name,
            "conditions": conditions,
            "conclusion": conclusion,
            "weight": weight
        })
        self.save_rules()
    
    def add_probabilistic_model(self, name: str, model: Dict[str, Any]) -> None:
        """Add a probabilistic model (e.g., Bayesian network config)."""
        self._rules["probabilistic"][name] = model
        self.save_rules()


class HypothesisGenerator:
    """Specialized hypothesis generation for different domains."""
    
    def __init__(self, reasoning_engine: ReasoningEngine):
        self.engine = reasoning_engine
    
    def generate_coaching_hypotheses(self, prospect: Any, research: Any) -> List[Any]:
        """Generate coaching-specific hypotheses from prospect and research."""
        hypotheses = []
        
        # Hypothesis: Coaching needed for specific competency
        for comp in prospect.content.competency_codes:
            h = Hypothesis(
                hypothesis_id=f"HYP-{generate_id()}",
                description=f"Trainee needs coaching on competency {comp}",
                premises=[f"Prospect identifies {comp}", f"Research supports {comp}"],
                evidence_refs=research.content.evidence_refs,
                score=0.8,
                metadata={"type": "coaching_need", "competency": comp}
            )
            hypotheses.append(h)
        
        # Hypothesis: Specific modality most effective
        modality_h = Hypothesis(
            hypothesis_id=f"HYP-{generate_id()}",
            description=f"Modality {research.content.recommended_modality} most effective for this prospect",
            premises=[f"Research recommends {research.content.recommended_modality}"],
            evidence_refs=research.content.evidence_refs,
            score=0.7,
            metadata={"type": "modality_selection", "modality": research.content.recommended_modality}
        )
        hypotheses.append(modality_h)
        
        return hypotheses
    
    def generate_safety_hypotheses(self, signal: Any) -> List[Any]:
        """Generate safety-related hypotheses from anomaly signals."""
        hypotheses = []
        
        if signal.content.severity and signal.content.severity > 0.8:
            h = Hypothesis(
                hypothesis_id=f"HYP-{generate_id()}",
                description="Safety-critical anomaly requires immediate instructor intervention",
                premises=[f"Signal severity {signal.content.severity}"],
                evidence_refs=[signal.content.evidence_refs[0]] if signal.content.evidence_refs else [],
                score=0.95,
                metadata={"type": "safety_critical", "signal_id": signal.content.event_id}
            )
            hypotheses.append(h)
        
        return hypotheses