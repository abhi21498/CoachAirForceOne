# ADR-002: Event Bus Architecture

## Status
Accepted

## Date
2026-07-25

## Context
All 8 harnesses must communicate asynchronously without direct coupling. Need a central publish-subscribe backbone with durability, schema validation, and fault tolerance.

## Decision
Central EventBus with:
- **Publish/Subscribe**: Typed topics with subscriber filtering
- **Schema Registry**: Schema versioning and validation (v1)
- **Delivery Guarantees**: AT_LEAST_ONCE with retries
- **Circuit Breaker**: Per-subscriber failure threshold (5 failures → OPEN → HALF_OPEN)
- **Dead Letter Queue**: Failed deliveries after max retries
- **Event Log**: In-memory replay for debugging/audit

### Topics (EventTopics enum)
- `coach.signal.raw` - Raw telemetry signals
- `coach.signal.detected` - Anomaly-detected signals
- `coach.prospect.candidate` - Scored prospect candidates
- `coach.research.pack` - Research context packs
- `coach.outreach.draft` - Generated coaching drafts
- `coach.review.decision` - Human review decisions
- `coach.conversation.update` - Conversation state changes
- `coach.learning.event` - Learning loop outcomes
- `coach.governance.action` - Governance validation results
- `coach.governance.cleared` - Governance-cleared content
- `coach.governance.validation_request` - Governance validation requests

### Circuit Breaker
- Threshold: 5 consecutive failures
- Timeout: 30 seconds before HALF_OPEN
- State: CLOSED → OPEN → HALF_OPEN → CLOSED

### Dead Letter Queue
- Captures: failed deliveries after 3 retries
- Per-subscriber tracking
- Replay capability

## Consequences
- **Decoupling**: Harnesses communicate only via topics
- **Observability**: Full event log for replay/debugging
- **Resilience**: Circuit breaker prevents cascade failures
- **Schema Evolution**: Versioned topics enable gradual migration
- **Audit**: Complete event log for compliance

## Alternatives Considered
| Alternative | Pros | Cons | Decision |
|-------------|------|------|----------|
| Direct harness calls | Simple | Tight coupling; no observability | Rejected |
| Message queue (RabbitMQ/Kafka) | Durability, scaling | External dependency; overkill for in-process | Rejected (prod may use) |
| In-memory EventBus (chosen) | Simple, fast, testable | Not durable across restarts | Accepted (dev) |
| NATS JetStream | Durable, scalable | External dependency | Future (prod) |

## Related
- kernel/event_bus.py
- kernel/models.py (EventTopics enum)
- All harness fetcher/publisher implementations