# ADR-005: Hash-Chained Append-Only Storage

## Status
Accepted

## Date
2026-07-25

## Context
All kernel stores (Intent, Assumption, Evidence, Knowledge) require tamper-evidence and audit trail.

## Decision
All kernel stores use `AppendOnlyStore` with `HashChainMixin`:
- Each record includes `prev_hash` linking to previous record
- Merkle root computed for batch verification
- Store integrity verified on open/close
- Records immutable once appended

## Consequences
- Tamper-evident audit trail for all kernel records
- Hash chain enables Merkle proof verification
- SQLite temp dir cleanup issue on Windows (cosmetic, non-blocking)

## Alternatives Considered
- Standard DB with audit table: Rejected - no cryptographic tamper evidence
- Event sourcing without hashing: Rejected - no integrity guarantee
- Blockchain: Rejected - overkill for internal stores

## Related
- kernel/storage.py: AppendOnlyStore, HashChainMixin
- kernel/intent_store.py, assumption_store.py, evidence_store.py