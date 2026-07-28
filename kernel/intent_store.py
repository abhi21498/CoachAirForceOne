"""
Intent Store - Immutable project intent storage.
Holds the project vision, success metrics, stakeholders, and constraints.
Frozen after M1; changes require ADR.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
from pathlib import Path

from .models import IntentRecord, now_ms, generate_id
from .storage import create_intent_store, AppendOnlyStore


class IntentStore:
    """
    Immutable intent storage.
    Once frozen (post-M1), modifications require ADR.
    """
    
    def __init__(self, db_path: str = "data/kernel/intent.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._store: AppendOnlyStore = create_intent_store(str(self.db_path))
        self._frozen = False
        self._current_intent: Optional[Any] = None
        self._load_current()
    
    def _load_current(self) -> None:
        """Load the latest intent record."""
        from .models import IntentRecord
        self._current_intent = self._store.get_latest()
    
    @property
    def is_frozen(self) -> bool:
        return self._frozen
    
    @property
    def current(self) -> Optional[Any]:
        return self._current_intent
    
    def record_intent(
        self,
        vision: str,
        success_metrics: Dict[str, Any],
        stakeholders: List[Dict[str, str]],
        scope: Dict[str, Any],
        constraints: List[str],
        adr_ref: Optional[str] = None
    ) -> IntentRecord:
        """
        Record a new intent (or updated intent post-M1 with ADR).
        """
        if self._frozen and adr_ref is None:
            raise PermissionError("Intent is frozen. Changes require ADR reference.")
        
        intent = IntentRecord(
            intent_id=generate_id("INTENT-"),
            vision=vision,
            success_metrics=success_metrics,
            stakeholders=stakeholders,
            scope=scope,
            constraints=constraints,
        )
        
        if adr_ref:
            intent.metadata = {"adr_ref": adr_ref}
        
        self._store.append(intent)
        self._current_intent = intent
        return intent
    
    def freeze(self) -> None:
        """Freeze intent - no further changes without ADR."""
        if self._current_intent:
            self._current_intent.frozen = True
            self._store.append(self._current_intent)
        self._frozen = True
    
    def get_intent(self) -> Optional[Any]:
        """Get current intent (alias for current)."""
        return self._current_intent
    
    def verify_integrity(self) -> tuple[bool, List[str]]:
        """Verify hash chain integrity."""
        return self._store.verify_chain()
    
    def get_history(self) -> List[Any]:
        """Get all intent versions (for audit)."""
        return self._store.query()
    
    def close(self) -> None:
        self._store.close()
    
    def __enter__(self) -> "IntentStore":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()