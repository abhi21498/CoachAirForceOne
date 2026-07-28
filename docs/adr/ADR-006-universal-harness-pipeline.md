# ADR-006: Universal Harness Pipeline (14 Steps)

## Status
Accepted

## Date
2026-07-25

## Context
All 8 harnesses must follow consistent engineering methodology with traceability to kernel services.

## Decision
Every harness implements 14-step Universal Harness Pipeline:

1. **Intent Capture** - Define harness purpose and success criteria
2. **Understanding** - Analyze inputs, constraints, context
3. **Evidence Collection** - Gather data from kernel stores, event bus
4. **Reasoning** - Apply kernel Reasoning Engine to generate hypotheses
5. **Decision** - Kernel Decision Maker selects action
6. **Implementation** - Execute harness-specific logic
7. **Observation** - Monitor outputs, collect metrics
8. **Knowledge Update** - Kernel Knowledge Updater captures learnings
9. **Evidence Logging** - Store evidence to kernel Evidence Log
10. **Assumption Tracking** - Update assumption confidences
11. **Intent Verification** - Check against frozen Intent Record
12. **Failure Intelligence** - Feed FIE for anomaly detection
13. **Regression Intelligence** - Feed RIE for regression detection
14. **Unknown Discovery** - Feed UDE for novel patterns

## Kernel Integration Points
- Intent Store (steps 1, 11)
- Assumption Store (steps 10, 14)
- Evidence Log (steps 3, 9)
- Reasoning Engine (step 4)
- Decision Maker (step 5)
- Knowledge Updater (step 8)
- FIE/RIE/UDE (steps 12, 13, 14)

## Consequences
- Consistent harness behavior and traceability
- All harnesses feed organizational intelligence
- Freeze boundaries enforced via Intent Store
- Cross-harness learning via Knowledge Updater

## Alternatives Considered
- Per-harness custom pipelines: Rejected - no cross-harness learning
- Simplified 7-step: Rejected - misses intelligence engine integration
- External workflow engine: Rejected - kernel must control

## Related
- docs/04-harness-engineering/engineering-kernel.md
- docs/04-harness-engineering/harness-catalog.md