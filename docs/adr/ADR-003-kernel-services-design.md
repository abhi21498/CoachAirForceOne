# ADR-003: Kernel Services Design

## Status
Accepted

## Date
2026-07-25

## Context
The HEOS Engineering Kernel provides shared services to all harnesses. Need well-defined, testable services with clear interfaces.

## Decision
Kernel composed of these services:

### 1. Intent Store (`intent_store.py`)
- Immutable project intent records with hash chaining
- Freeze mechanism prevents modification
- Integrity verification via Merkle root
- Fields: vision, success_metrics, stakeholders, scope, constraints

### 2. Assumption Store (`assumption_store.py`)
- Explicit assumptions with confidence tracking
- Categories: TECHNICAL, BUSINESS, ENVIRONMENTAL, DATA, ORGANIZATIONAL
- Confidence: 0.0-1.0 with update history
- Status: ACTIVE, VIOLATED, DEPRECATED, CONFIRMED, VALIDATED
- Risk assessment and mitigation tracking

### 3. Evidence Store (`evidence_store.py`)
- Immutable evidence entries with hash chaining
- Supports querying by type, source, time range
- Integrity verification via Merkle root
- Types: DOCUMENT, TEST_RESULT, SIMULATION_LOG, EXPERT_OPINION, etc.

### 4. Reasoning Engine (`reasoning_engine.py`)
- Generates hypotheses from evidence
- Symbolic rules + statistical inference
- Produces hypotheses with confidence scores
- Feeds Decision Maker

### 5. Decision Maker (`decision_maker.py`)
- Evaluates hypotheses against criteria
- Outputs decisions with rationale
- Tracks decision quality metrics
- Feeds Knowledge Updater

### 6. Knowledge Updater (`knowledge_updater.py`)
- Captures learnings from outcomes
- Updates assumption confidences
- Updates evidence weights
- Maintains knowledge base for future loops

### 7. Service Registry (`service_registry.py`)
- Service discovery with health endpoints
- Schema compatibility checking
- Heartbeat-based health monitoring
- Capability-based lookup

### 8. Event Bus (`event_bus.py`)
- See ADR-002 for full details
- Central pub/sub with circuit breaker, DLQ

### 9. Failure Intelligence Engine (`failure_intelligence.py`)
- Anomaly detection in harness outputs
- Root cause analysis patterns
- Feeds assumption violation detection

### 10. Regression Intelligence Engine (`regression_intelligence.py`)
- Detects performance/quality regressions
- Compares against historical baselines
- Triggers assumption re-evaluation

### 11. Unknown Discovery Engine (`unknown_discovery.py`)
- Novel pattern detection
- Out-of-distribution input identification
- Feeds assumption generation

## Storage Foundation (`storage.py`)
All stores inherit:
- `AppendOnlyStore` - immutable append-only with hash chaining
- `HashChainMixin` - Merkle root verification
- `HashChainMixin.prev_hash` links to previous record
- Store integrity verified on open/close

## Consequences
- **Testability**: Each service independently testable (34 kernel tests)
- **Traceability**: Every record linked to evidence/assumptions
- **Auditability**: Hash chains provide tamper evidence
- **Extensibility**: New intelligence engines pluggable
- **Verification**: Integrity check on every store access

## Alternatives Considered
| Alternative | Pros | Cons | Decision |
|-------------|------|------|----------|
| Monolithic kernel | Simple | Hard to test/evolve | Rejected |
| External services (etcd, Consul) | Production-grade | External deps; complexity | Rejected (dev) |
| Database-backed stores | Durability | Schema coupling; no hash chain | Rejected |
| In-memory stores (chosen) | Fast, testable, hash-chain native | Not durable across restarts | Accepted (dev) |

## Related
- kernel/*.py (all kernel modules)
- tests/test_kernel.py (34 tests)
- ADR-005 (hash-chained storage)
- ADR-004/006 (kernel integration in pipeline)