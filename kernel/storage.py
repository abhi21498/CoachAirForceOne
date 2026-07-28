"""
Append-only, hash-chained storage abstraction for Kernel data stores.
Provides tamper-evident persistence with Merkle tree verification.
"""

from __future__ import annotations
import json
import os
import sqlite3
import hashlib
from abc import ABC, abstractmethod
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, Iterator

from .models import HashChainMixin, now_ms, hash_content

T = TypeVar('T')


@dataclass
class StoreConfig:
    """Configuration for a kernel store."""
    name: str
    db_path: str
    table_name: str
    schema_sql: str
    index_sql: List[str]
    # Optional callable to extract extra columns from record for INSERT
    # Returns dict of column_name -> value
    extra_columns_fn: Optional[Callable[[Any], Dict[str, Any]]] = None
    # Field name in the record to use for ID-based lookups (default: "id")
    id_field: str = "id"


class AppendOnlyStore(Generic[T]):
    """
    Generic append-only store with hash chaining.
    All records are immutable once written; updates create new versions.
    """
    
    def __init__(self, config: StoreConfig, record_type: Type[T]):
        self.config = config
        self.record_type = record_type
        self._conn: Optional[sqlite3.Connection] = None
        self._init_db()
    
    def _init_db(self) -> None:
        """Initialize database with schema and indexes."""
        os.makedirs(os.path.dirname(self.config.db_path), exist_ok=True)
        self._conn = sqlite3.connect(self.config.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        
        with self._conn:
            self._conn.execute(self.config.schema_sql)
            for idx_sql in self.config.index_sql:
                self._conn.execute(idx_sql)
    
    @contextmanager
    def transaction(self):
        """Transaction context manager."""
        if self._conn is None:
            raise RuntimeError("Database not initialized")
        try:
            yield self._conn
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise
    
    def _get_last_hash(self) -> str:
        """Get the hash of the most recent record."""
        with self._conn:
            cursor = self._conn.execute(
                f"SELECT current_hash FROM {self.config.table_name} ORDER BY rowid DESC LIMIT 1"
            )
            row = cursor.fetchone()
            return row[0] if row else ""
    
    def append(self, record: T) -> str:
        """
        Append a new immutable record.
        Returns the new record's hash.
        """
        if not isinstance(record, HashChainMixin):
            raise TypeError("Record must implement HashChainMixin")
        
        prev_hash = self._get_last_hash()
        record.seal(prev_hash)
        
        # Serialize for storage
        content = record.model_dump_json(exclude={"current_hash", "prev_hash"})
        record_json = json.dumps({
            "content": json.loads(content),
            "prev_hash": prev_hash,
            "current_hash": record.current_hash,
            "timestamp": now_ms()
        })
        
        # Extract extra columns if configured
        extra_columns = {}
        if self.config.extra_columns_fn:
            extra_columns = self.config.extra_columns_fn(record)
        
        # Build INSERT with extra columns
        if extra_columns:
            columns = ["record_json", "prev_hash", "current_hash", "timestamp"] + list(extra_columns.keys())
            placeholders = ["?"] * len(columns)
            values = [record_json, prev_hash, record.current_hash, now_ms()] + list(extra_columns.values())
        else:
            columns = ["record_json", "prev_hash", "current_hash", "timestamp"]
            placeholders = ["?"] * 4
            values = [record_json, prev_hash, record.current_hash, now_ms()]
        
        with self.transaction() as conn:
            conn.execute(
                f"INSERT INTO {self.config.table_name} ({', '.join(columns)}) VALUES ({', '.join(placeholders)})",
                values
            )
        
        return record.current_hash
    
    def get_latest(self) -> Optional[T]:
        """Get the most recent record."""
        with self._conn:
            cursor = self._conn.execute(
                f"SELECT record_json FROM {self.config.table_name} ORDER BY rowid DESC LIMIT 1"
            )
            row = cursor.fetchone()
            if row:
                data = json.loads(row[0])
                return self.record_type(**data["content"])
        return None
    
    def get_by_id(self, record_id: str) -> Optional[T]:
        """Get record by ID field (assumes ID field exists in content)."""
        id_field = self.config.id_field
        with self._conn:
            cursor = self._conn.execute(
                f"SELECT record_json FROM {self.config.table_name} WHERE json_extract(record_json, '$.content.{id_field}') = ?",
                (record_id,)
            )
            row = cursor.fetchone()
            if row:
                data = json.loads(row[0])
                return self.record_type(**data["content"])
        return None
    
    def query(self, where_clause: str = "", params: tuple = ()) -> List[T]:
        """Query records with optional WHERE clause on JSON content."""
        sql = f"SELECT record_json FROM {self.config.table_name}"
        if where_clause:
            sql += f" WHERE {where_clause}"
        sql += " ORDER BY rowid"
        
        results = []
        with self._conn:
            cursor = self._conn.execute(sql, params)
            for row in cursor.fetchall():
                data = json.loads(row[0])
                results.append(self.record_type(**data["content"]))
        return results
    
    def verify_chain(self) -> tuple[bool, List[str]]:
        """
        Verify entire hash chain integrity.
        Returns (is_valid, list_of_errors).
        """
        errors = []
        prev_hash = ""
        
        with self._conn:
            cursor = self._conn.execute(
                f"SELECT rowid, record_json, prev_hash, current_hash FROM {self.config.table_name} ORDER BY rowid"
            )
            
            for row in cursor.fetchall():
                rowid, record_json, stored_prev, stored_current = row
                data = json.loads(record_json)
                
                # Verify prev_hash matches previous record
                if stored_prev != prev_hash:
                    errors.append(f"Row {rowid}: prev_hash mismatch (expected {prev_hash}, got {stored_prev})")
                
                # Verify current hash - use same serialization as append()
                content = json.dumps(data["content"], separators=(',', ':'), sort_keys=False)
                computed = hashlib.sha256((stored_prev + content).encode()).hexdigest()
                
                if computed != stored_current:
                    errors.append(f"Row {rowid}: current_hash mismatch")
                
                prev_hash = stored_current
        
        return len(errors) == 0, errors
    
    def count(self) -> int:
        """Count total records."""
        with self._conn:
            cursor = conn.execute(f"SELECT COUNT(*) FROM {self.config.table_name}")
            return cursor.fetchone()[0]
    
    def close(self) -> None:
        """Close database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None
    
    def __enter__(self) -> "AppendOnlyStore[T]":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()


# =============================================================================
# Pre-configured Store Factories
# =============================================================================

def create_intent_store(db_path: str) -> AppendOnlyStore:
    """Create Intent Store."""
    config = StoreConfig(
        name="intent_store",
        db_path=db_path,
        table_name="intent_records",
        schema_sql="""
            CREATE TABLE IF NOT EXISTS intent_records (
                rowid INTEGER PRIMARY KEY AUTOINCREMENT,
                record_json TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL UNIQUE,
                timestamp INTEGER NOT NULL
            )
        """,
        index_sql=[
            "CREATE INDEX IF NOT EXISTS idx_intent_hash ON intent_records(current_hash)",
            "CREATE INDEX IF NOT EXISTS idx_intent_timestamp ON intent_records(timestamp)",
        ]
    )
    from .models import IntentRecord
    return AppendOnlyStore(config, IntentRecord)


def create_assumption_store(db_path: str) -> AppendOnlyStore:
    """Create Assumption Store."""
    config = StoreConfig(
        name="assumption_store",
        db_path=db_path,
        table_name="assumption_records",
        schema_sql="""
            CREATE TABLE IF NOT EXISTS assumption_records (
                rowid INTEGER PRIMARY KEY AUTOINCREMENT,
                record_json TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL UNIQUE,
                timestamp INTEGER NOT NULL
            )
        """,
        index_sql=[
            "CREATE INDEX IF NOT EXISTS idx_assumption_hash ON assumption_records(current_hash)",
            "CREATE INDEX IF NOT EXISTS idx_assumption_id ON assumption_records(json_extract(record_json, '$.content.assumption_id'))",
            "CREATE INDEX IF NOT EXISTS idx_assumption_status ON assumption_records(json_extract(record_json, '$.content.status'))",
        ]
    )
    from .models import AssumptionRecord
    return AppendOnlyStore(config, AssumptionRecord)


def create_evidence_store(db_path: str) -> AppendOnlyStore:
    """Create Evidence Log."""
    config = StoreConfig(
        name="evidence_log",
        db_path=db_path,
        table_name="evidence_records",
        schema_sql="""
            CREATE TABLE IF NOT EXISTS evidence_records (
                rowid INTEGER PRIMARY KEY AUTOINCREMENT,
                record_json TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL UNIQUE,
                timestamp INTEGER NOT NULL
            )
        """,
        index_sql=[
            "CREATE INDEX IF NOT EXISTS idx_evidence_hash ON evidence_records(current_hash)",
            "CREATE INDEX IF NOT EXISTS idx_evidence_id ON evidence_records(json_extract(record_json, '$.content.evidence_id'))",
            "CREATE INDEX IF NOT EXISTS idx_evidence_type ON evidence_records(json_extract(record_json, '$.content.type'))",
        ],
        id_field="evidence_id"
    )
    from .models import EvidenceRecord
    return AppendOnlyStore(config, EvidenceRecord)


def create_decision_store(db_path: str) -> AppendOnlyStore:
    """Create Decision Log."""
    config = StoreConfig(
        name="decision_log",
        db_path=db_path,
        table_name="decision_records",
        schema_sql="""
            CREATE TABLE IF NOT EXISTS decision_records (
                rowid INTEGER PRIMARY KEY AUTOINCREMENT,
                record_json TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL UNIQUE,
                timestamp INTEGER NOT NULL
            )
        """,
        index_sql=[
            "CREATE INDEX IF NOT EXISTS idx_decision_hash ON decision_records(current_hash)",
            "CREATE INDEX IF NOT EXISTS idx_decision_id ON decision_records(json_extract(record_json, '$.content.decision_id'))",
        ]
    )
    from .models import DecisionRecord
    return AppendOnlyStore(config, DecisionRecord)


def create_knowledge_store(db_path: str) -> AppendOnlyStore:
    """Create Knowledge Base (Organizational Memory)."""
    config = StoreConfig(
        name="knowledge_base",
        db_path=db_path,
        table_name="knowledge_artifacts",
        schema_sql="""
            CREATE TABLE IF NOT EXISTS knowledge_artifacts (
                rowid INTEGER PRIMARY KEY AUTOINCREMENT,
                record_json TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL UNIQUE,
                timestamp INTEGER NOT NULL
            )
        """,
        index_sql=[
            "CREATE INDEX IF NOT EXISTS idx_knowledge_hash ON knowledge_artifacts(current_hash)",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_type ON knowledge_artifacts(json_extract(record_json, '$.content.type'))",
            "CREATE INDEX IF NOT EXISTS idx_knowledge_source ON knowledge_artifacts(json_extract(record_json, '$.content.source'))",
        ]
    )
    from .models import KnowledgeArtifact
    return AppendOnlyStore(config, KnowledgeArtifact)


def create_failure_store(db_path: str) -> AppendOnlyStore:
    """Create Failure Insight Log."""
    config = StoreConfig(
        name="failure_intelligence",
        db_path=db_path,
        table_name="failure_insights",
        schema_sql="""
            CREATE TABLE IF NOT EXISTS failure_insights (
                rowid INTEGER PRIMARY KEY AUTOINCREMENT,
                record_json TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL UNIQUE,
                timestamp INTEGER NOT NULL
            )
        """,
        index_sql=[
            "CREATE INDEX IF NOT EXISTS idx_failure_hash ON failure_insights(current_hash)",
            "CREATE INDEX IF NOT EXISTS idx_failure_id ON failure_insights(json_extract(record_json, '$.content.insight_id'))",
        ]
    )
    from .models import FailureInsight
    return AppendOnlyStore(config, FailureInsight)