"""
Knowledge Updater - Integrates validated decisions into organizational memory.
Produces ADRs, updates assumptions, triggers model/prompt updates.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import json

from .models import (
    KnowledgeArtifact, DecisionRecord, FailureInsight, 
    RegressionOutcome, InvestigationOutcome, generate_id, now_ms
)
from .storage import create_knowledge_store, AppendOnlyStore


class KnowledgeType(str, Enum):
    ADR = "ADR"
    ASSUMPTION_DELTA = "ASSUMPTION_DELTA"
    EVIDENCE_ENTRY = "EVIDENCE_ENTRY"
    MODEL_VERSION = "MODEL_VERSION"
    PROMPT_VERSION = "PROMPT_VERSION"
    SOP_CHANGE = "SOP_CHANGE"
    PROCESS_IMPROVEMENT = "PROCESS_IMPROVEMENT"
    PREVENTIVE_RULE = "PREVENTIVE_RULE"


@dataclass
class KnowledgeUpdateResult:
    """Result of a knowledge update operation."""
    artifact_id: str
    type: KnowledgeType
    status: str  # CREATED, UPDATED, FAILED
    message: str


class KnowledgeUpdater:
    """
    Integrates validated decisions and intelligence outputs into organizational memory.
    Every engineering loop produces ≥1 knowledge artifact.
    """
    
    def __init__(
        self,
        intent_store: Any,
        assumption_store: Any,
        evidence_log: Any,
        adr_path: str = "docs/adr",
        knowledge_path: str = "data/kernel/knowledge.db"
    ):
        self.intent_store = intent_store
        self.assumption_store = assumption_store
        self.evidence_log = evidence_log
        self.adr_path = Path(adr_path)
        self.adr_path.mkdir(parents=True, exist_ok=True)
        self._store = create_knowledge_store(knowledge_path)
        self._adr_counter = self._load_adr_counter()
        self._artifacts_created = 0
    
    def _load_adr_counter(self) -> int:
        """Load next ADR number from existing files."""
        adr_files = list(self.adr_path.glob("ADR-*.md"))
        if not adr_files:
            return 0
        max_num = max(
            int(f.stem.split("-")[1].split("-")[0]) 
            for f in adr_files if "-" in f.stem
        )
        return max_num
    
    def integrate(self, decision: Any) -> KnowledgeArtifact:
        """
        Integrate a validated decision into organizational knowledge.
        Creates ADR and updates assumption/evidence stores.
        """
        artifact = KnowledgeArtifact(
            artifact_id=generate_id("KA-"),
            type=KnowledgeType.ADR,
            content={
                "decision_id": decision.content.decision_id,
                "hypothesis": decision.content.hypothesis,
                "outcome": decision.content.outcome,
                "rationale": decision.content.metadata.get("rationale"),
                "evidence": decision.content.evidence_used,
                "assumptions": decision.content.assumptions_used,
                "invariant_check": decision.content.invariant_check,
                "quality_gates": decision.content.quality_gates_passed,
            },
            source="DECISION_MAKER",
            related_ids=[decision.content.decision_id],
        )
        
        self._store.append(artifact)
        
        # Create ADR markdown file
        self._create_adr_file(artifact)
        
        self._artifacts_created += 1
        return artifact
    
    def _create_adr_file(self, artifact: Any) -> str:
        """Create ADR markdown file."""
        self._adr_counter += 1
        adr_num = f"{self._adr_counter:04d}"
        adr_id = f"ADR-{adr_num}"
        
        content = artifact.content
        
        md = f"""# {adr_id}: {content.get('hypothesis', 'Decision')}

## Status
Accepted

## Context
{content.get('hypothesis', '')}

## Decision
Selected hypothesis: {content.get('outcome', '')}

## Rationale
{content.get('rationale', '')}

## Evidence
- {chr(10).join(f'- {e}' for e in content.get('evidence', []))}

## Assumptions
- {chr(10).join(f'- {a}' for a in content.get('assumptions', []))}

## Consequences
### Positive
- Invariant check: {'PASS' if content.get('invariant_check') else 'FAIL'}
- Quality gates: {'PASS' if content.get('quality_gates') else 'FAIL'}

### Negative
- Requires monitoring of assumptions

## Related
- Decision: {content.get('decision_id', '')}
- Evidence: {', '.join(content.get('evidence', []))}
- Assumptions: {', '.join(content.get('assumptions', []))}
"""
        
        adr_file = self.adr_path / f"{adr_id}-{generate_id('adr')}.md"
        with open(adr_file, "w") as f:
            f.write(md)
        
        return str(adr_file)
    
    def update_assumption_from_decision(
        self,
        assumption_id: str,
        new_confidence: float,
        evidence_ref: str,
        reason: str
    ) -> bool:
        """Update assumption confidence based on decision outcome."""
        assumption = self.assumption_store.get_assumption(assumption_id)
        if not assumption:
            return False
        
        old_confidence = assumption.content.confidence
        assumption.content.confidence = new_confidence
        assumption.content.evidence_refs.append(evidence_ref)
        assumption.content.last_reviewed = now_ms()
        
        # Re-append with updated confidence (creates new version)
        self.assumption_store._store.append(assumption)
        
        # Log evidence of change
        self.evidence_log.log_evidence(
            type="MEASUREMENT",
            title=f"Assumption Confidence Update: {assumption_id}",
            description=f"Confidence updated from {old_confidence} to {new_confidence}. Reason: {reason}",
            supports=[assumption_id],
            confidence_weight=1.0,
            source="KNOWLEDGE_UPDATER",
            artifacts=[generate_id()],
            metadata={"assumption_id": assumption_id, "old_confidence": old_confidence, "new_confidence": new_confidence}
        )
        
        return True
    
    def integrate_failure_insight(self, insight: Any) -> KnowledgeArtifact:
        """Integrate a Failure Intelligence Engine insight."""
        artifact = KnowledgeArtifact(
            artifact_id=generate_id("KA-"),
            type=KnowledgeType.PROCESS_IMPROVEMENT,
            content={
                "insight_id": insight.content.insight_id,
                "failure_id": insight.content.failure_id,
                "category": insight.content.category,
                "severity": insight.content.severity,
                "root_causes": insight.content.root_causes,
                "violated_assumptions": insight.content.violated_assumptions,
                "recommended_actions": insight.content.recommended_actions,
            },
            source="FAILURE_INTELLIGENCE",
            related_ids=[insight.content.insight_id, insight.content.failure_id],
        )
        
        self._store.append(artifact)
        
        # Update assumptions if violated
        for av in insight.content.violated_assumptions:
            if av.get("confidence", 1.0) < 0.5:
                self.update_assumption_from_decision(
                    av.get("assumption_id", ""),
                    av.get("confidence", 0.5),
                    insight.content.insight_id,
                    f"Violated per FIE insight {insight.content.insight_id}"
                )
        
        # Create preventive rules from actions
        for action in insight.content.recommended_actions:
            self._create_preventive_rule(action, insight.content.insight_id)
        
        self._artifacts_created += 1
        return artifact
    
    def integrate_regression_outcome(self, outcome: Any) -> KnowledgeArtifact:
        """Integrate a Regression Intelligence outcome."""
        artifact = KnowledgeArtifact(
            artifact_id=generate_id("KA-"),
            type=KnowledgeType.PREVENTIVE_RULE,
            content={
                "outcome_id": outcome.content.outcome_id,
                "alert_id": outcome.content.alert_id,
                "action_taken": outcome.content.action_taken,
                "status": outcome.content.status,
                "effectiveness": outcome.content.effectiveness,
                "lessons_learned": outcome.content.lessons_learned,
            },
            source="REGRESSION_INTELLIGENCE",
            related_ids=[outcome.content.outcome_id, outcome.content.alert_id],
        )
        
        self._store.append(artifact)
        
        # Create preventive rule if effectiveness high
        if outcome.content.effectiveness and outcome.content.effectiveness > 0.8:
            self._create_preventive_rule(
                {"description": outcome.content.lessons_learned},
                outcome.content.outcome_id
            )
        
        self._artifacts_created += 1
        return artifact
    
    def integrate_unknown_discovery(self, outcome: Any) -> KnowledgeArtifact:
        """Integrate an Unknown Discovery Engine investigation outcome."""
        artifact = KnowledgeArtifact(
            artifact_id=generate_id("KA-"),
            type=KnowledgeType.ASSUMPTION_DELTA if outcome.content.outcome == "CONFIRMED" else KnowledgeType.EVIDENCE_ENTRY,
            content={
                "investigation_id": outcome.content.investigation_id,
                "outcome": outcome.content.outcome,
                "finding": outcome.content.finding,
                "artifact_type": outcome.content.artifact_type,
                "content": outcome.content.content,
                "evidence_refs": outcome.content.evidence_refs,
            },
            source="UNKNOWN_DISCOVERY",
            related_ids=[outcome.content.investigation_id],
        )
        
        self._store.append(artifact)
        
        # Update assumption if new one discovered
        if outcome.content.outcome == "CONFIRMED" and outcome.content.artifact_type == "NEW_ASSUMPTION":
            # Would create new assumption in assumption store
            pass
        
        self._artifacts_created += 1
        return artifact
    
    def integrate_learning_event(self, event: Any) -> KnowledgeArtifact:
        """Integrate a Feedback/Learning Harness learning event."""
        artifact = KnowledgeArtifact(
            artifact_id=generate_id("KA-"),
            type=KnowledgeType.MODEL_VERSION if event.content.triggered_update == "MODEL_FINETUNE" else KnowledgeType.PROMPT_VERSION,
            content={
                "event_id": event.content.event_id,
                "thread_id": event.content.thread_id,
                "reward": event.content.reward,
                "triggered_update": event.content.triggered_update,
                "update_details": event.content.update_details,
            },
            source="FEEDBACK_LEARNING",
            related_ids=[event.content.event_id, event.content.thread_id],
        )
        
        self._store.append(artifact)
        self._artifacts_created += 1
        return artifact
    
    def _create_preventive_rule(self, action: Dict[str, Any], source_id: str) -> None:
        """Create a preventive rule from an improvement action."""
        rule = KnowledgeArtifact(
            artifact_id=generate_id("KA-"),
            type=KnowledgeType.PREVENTIVE_RULE,
            content={
                "description": action.get("description", ""),
                "priority": action.get("priority", "P2"),
                "owner": action.get("owner", ""),
                "due": action.get("due", ""),
                "verification": action.get("verification", ""),
                "source": source_id,
            },
            source="PREVENTIVE_ACTION",
            related_ids=[source_id],
        )
        self._store.append(artifact)
    
    def create_adr(
        self,
        title: str,
        context: str,
        decision: str,
        consequences: Dict[str, List[str]],
        related: List[str]
    ) -> str:
        """Create an Architecture Decision Record directly."""
        self._adr_counter += 1
        adr_num = f"{self._adr_counter:04d}"
        adr_id = f"ADR-{adr_num}"
        
        md = f"""# {adr_id}: {title}

## Status
Accepted

## Context
{context}

## Decision
{decision}

## Consequences
### Positive
{chr(10).join(f'- {c}' for c in consequences.get('positive', []))}

### Negative
{chr(10).join(f'- {c}' for c in consequences.get('negative', []))}

## Related
{chr(10).join(f'- {r}' for r in related)}
"""
        
        adr_file = self.adr_path / f"{adr_id}-{generate_id('adr')}.md"
        with open(adr_file, "w") as f:
            f.write(md)
        
        return str(adr_file)
    
    def get_artifacts_since(self, since_ms: int) -> List[Any]:
        """Get all knowledge artifacts created since timestamp."""
        return [
            a for a in self._store.query()
            if a.content.get("timestamp", 0) >= since_ms
        ]
    
    def get_artifact_count(self) -> int:
        return self._artifacts_created
    
    def verify_integrity(self) -> tuple[bool, List[str]]:
        return self._store.verify_chain()
    
    def close(self) -> None:
        self._store.close()
    
    def __enter__(self) -> "KnowledgeUpdater":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()