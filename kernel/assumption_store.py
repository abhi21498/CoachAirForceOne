"""
Assumption Store - Explicit assumption management with confidence tracking.
Each assumption has evidence links and confidence that evolves.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Union
from pathlib import Path

from .models import (
    AssumptionRecord, AssumptionStatus, ConfidenceLevel,
    generate_id, now_ms
)
from .storage import create_assumption_store, AppendOnlyStore


class AssumptionStore:
    """
    Explicit assumption management with confidence tracking.
    Each assumption has evidence links and confidence that evolves.
    """
    
    def __init__(self, db_path: str = "data/kernel/assumptions.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._store: AppendOnlyStore = create_assumption_store(str(self.db_path))
        self._cache: Dict[str, Any] = {}
        self._load_cache()
    
    def _load_cache(self) -> None:
            """Load all assumptions into memory for fast lookup."""
            for record in self._store.query():
                self._cache[record.assumption_id] = record
    
    def add_assumption(
        self,
        statement: str,
        category: str,  # TECHNICAL, BUSINESS, ENVIRONMENTAL, ORGANIZATIONAL, DATA
        confidence: float,
        evidence_refs: List[str],
        owner: str,
        verification_method: str,
        risk_if_wrong: str,
        mitigation: Optional[str] = None
    ) -> AssumptionRecord:
        """Add a new explicit assumption."""
        assumption = AssumptionRecord(
            assumption_id=generate_id("ASSUM-"),
            statement=statement,
            category=category,
            confidence=confidence,
            evidence_refs=evidence_refs,
            owner=owner,
            verification_method=verification_method,
            risk_if_wrong=risk_if_wrong,
            mitigation=mitigation,
            status=AssumptionStatus.ACTIVE,
        )
        
        self._store.append(assumption)
        self._cache[assumption.assumption_id] = assumption
        return assumption
    
    def get_assumption(self, assumption_id: str) -> Optional[Any]:
        return self._cache.get(assumption_id)
    
    def get_assumptions(self, filter: Optional[Dict[str, Any]] = None) -> List[Any]:
        """Get assumptions with optional filtering."""
        results = list(self._cache.values())
        if filter:
            if "category" in filter:
                results = [a for a in results if a.category == filter["category"]]
            if "confidence" in filter:
                results = [a for a in results if a.confidence == filter["confidence"]]
            if "status" in filter:
                results = [a for a in results if a.status == filter["status"]]
        return results
    
    def update_confidence(
        self,
        assumption_id: str,
        new_confidence: float,
        evidence_ref: str,
        reason: str
    ) -> AssumptionRecord:
        """Update assumption confidence based on new evidence."""
        assumption = self._cache.get(assumption_id)
        if not assumption:
            raise ValueError(f"Assumption {assumption_id} not found")
        
        # Create new version with updated confidence
        updated = AssumptionRecord(
            assumption_id=assumption_id,
            statement=assumption.statement,
            category=assumption.category,
            confidence=new_confidence,
            evidence_refs=assumption.evidence_refs + [evidence_ref],
            owner=assumption.owner,
            verification_method=assumption.verification_method,
            risk_if_wrong=assumption.risk_if_wrong,
            mitigation=assumption.mitigation,
            status=assumption.status,
            metadata={
                **assumption.metadata,
                "confidence_history": assumption.metadata.get("confidence_history", []) + [
                    {
                        "from": assumption.confidence,
                        "to": new_confidence,
                        "evidence_ref": evidence_ref,
                        "reason": reason,
                        "timestamp": now_ms(),
                    }
                ]
            }
        )
        
        self._store.append(updated)
        self._cache[assumption_id] = updated
        return updated
    
    def mark_violated(
        self,
        assumption_id: str,
        evidence_ref: str,
        reason: str
    ) -> AssumptionRecord:
        """Mark assumption as violated based on evidence."""
        assumption = self._cache.get(assumption_id)
        if not assumption:
            raise ValueError(f"Assumption {assumption_id} not found")
        
        violated = AssumptionRecord(
            assumption_id=assumption_id,
            statement=assumption.statement,
            category=assumption.category,
            confidence=0.2,  # Low confidence when violated
            evidence_refs=assumption.evidence_refs + [evidence_ref],
            owner=assumption.owner,
            verification_method=assumption.verification_method,
            risk_if_wrong=assumption.risk_if_wrong,
            mitigation=assumption.mitigation,
            status=AssumptionStatus.VIOLATED,
            metadata={
                **assumption.metadata,
                "violation": {
                    "evidence_ref": evidence_ref,
                    "reason": reason,
                    "timestamp": now_ms(),
                }
            }
        )
        
        self._store.append(violated)
        self._cache[assumption_id] = violated
        return violated
    
    def mark_validated(
        self,
        assumption_id: str,
        evidence_ref: str
    ) -> AssumptionRecord:
        """Mark assumption as validated with new evidence."""
        assumption = self._cache.get(assumption_id)
        if not assumption:
            raise ValueError(f"Assumption {assumption_id} not found")
        
        validated = AssumptionRecord(
            assumption_id=assumption_id,
            statement=assumption.statement,
            category=assumption.category,
            confidence=0.95,  # High confidence when validated
            evidence_refs=assumption.evidence_refs + [evidence_ref],
            owner=assumption.owner,
            verification_method=assumption.verification_method,
            risk_if_wrong=assumption.risk_if_wrong,
            mitigation=assumption.mitigation,
            status=AssumptionStatus.VALIDATED,
            metadata={
                **assumption.metadata,
                "validation": {
                    "evidence_ref": evidence_ref,
                    "timestamp": now_ms(),
                }
            }
        )
        
        self._store.append(validated)
        self._cache[assumption_id] = validated
        return validated
    
    def get_high_risk_uncertain(self) -> List[Any]:
        """Get high-risk assumptions with low/medium confidence (for spikes)."""
        return [
            a for a in self._cache.values()
            if a.risk_if_wrong in ["HIGH", "CRITICAL"]
            and a.confidence < 0.7
            and a.status == AssumptionStatus.ACTIVE
        ]
    
    def get_all(self) -> List[Any]:
        return list(self._cache.values())
    
    def verify_integrity(self) -> tuple[bool, List[str]]:
        return self._store.verify_chain()
    
    def close(self) -> None:
        self._store.close()
    
    def __enter__(self) -> "AssumptionStore":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()