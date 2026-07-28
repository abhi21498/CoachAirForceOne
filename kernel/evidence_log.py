"""
Evidence Log - Immutable, append-only evidence records.
Every piece of evidence is cryptographically chained for tamper evidence.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Union
from pathlib import Path
from enum import Enum

from .models import EvidenceRecord, EvidenceType, generate_id, now_ms
from .storage import create_evidence_store, AppendOnlyStore


class EvidenceLog:
    """
    Immutable, cryptographically chained evidence log.
    Each entry is signed with SHA-256 hash chain for tamper evidence.
    """
    
    def __init__(self, db_path: str = "data/kernel/evidence.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._store = create_evidence_store(str(self.db_path))
        self._last_hash = self._get_last_hash()
    
    def _get_last_hash(self) -> str:
        """Get the hash of the last entry for chaining."""
        latest = self._store.get_latest()
        if latest:
            return latest.current_hash
        return "0" * 64  # genesis hash
    
    def log_evidence(
        self,
        type: str,
        title: str,
        description: str,
        supports: List[str],
        confidence_weight: float,
        source: str,
        artifacts: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ) -> EvidenceRecord:
        """
        Log a new piece of evidence.
        Evidence is immutable once logged.
        """
        evidence = EvidenceRecord(
            evidence_id=generate_id("EV-"),
            type=type,
            title=title,
            description=description,
            supports=supports,
            confidence_weight=confidence_weight,
            source=source,
            artifacts=artifacts,
            prev_hash=self._last_hash,
            metadata=metadata or {},
        )
        
        self._store.append(evidence)
        self._last_hash = evidence.current_hash
        return evidence
    
    def query_evidence(self, predicate: callable) -> List[Any]:
        """Query evidence by predicate function."""
        return self._store.query(predicate)
    
    def get_evidence(self, evidence_id: str) -> Optional[Any]:
        """Get evidence by ID."""
        return self._store.get_by_id(evidence_id)
    
    def get_evidence_for(self, target_id: str) -> List[Any]:
        """Get all evidence supporting a target (assumption, decision, etc.)."""
        return [
            e for e in self._store.query()
            if target_id in e.supports
        ]
    
    def get_all(self) -> List[Any]:
        return self._store.query()
    
    def get_by_type(self, type: str) -> List[Any]:
        return [e for e in self._store.query() if e.type == type]
    
    def verify_chain(self) -> tuple[bool, List[str]]:
        """Verify cryptographic chain integrity."""
        return self._store.verify_chain()
    
    def get_chain_head(self) -> str:
        """Get current chain head hash."""
        return self._last_hash
    
    def verify_integrity(self) -> tuple[bool, List[str]]:
        """Alias for verify_chain."""
        return self.verify_chain()
    
    def close(self) -> None:
        self._store.close()
    
    def __enter__(self) -> "EvidenceLog":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()