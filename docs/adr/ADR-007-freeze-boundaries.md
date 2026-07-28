# ADR-007: Freeze Boundaries via ADR

## Status
Accepted

## Date
2026-07-25

## Context
Milestone artifacts must be frozen to prevent uncontrolled changes. Changes require formal review.

## Decision
Freeze boundaries enforced via ADR process:

| Milestone | Artifacts Frozen | Unfreeze Mechanism |
|-----------|------------------|---------------------|
| M1 | Intent, Assumptions, Evidence, Invariants, Engineering Kernel definition | ADR |
| M2 | Requirements, Use Cases, User Stories | ADR |
| M3 | HLD diagrams, Architecture index | ADR |
| M4 | LLD specs, Interface contracts | ADR |
| M5+ | Implementation conforms to frozen specs | ADR for spec changes |

## Process
1. Change request submitted with rationale
2. Impact analysis across dependent artifacts
3. ADR written documenting change and alternatives
4. Review and approval required
5. Affected artifacts updated and re-frozen

## Consequences
- Prevents scope creep and silent spec drift
- Traceability from code to frozen specs
- ADR history documents architectural evolution
- Enables M17 knowledge capture

## Alternatives Considered
- Git branch protection only: Rejected - no rationale documentation
- Change control board: Rejected - too heavyweight for this project
- No freeze: Rejected - leads to spec drift

## Related
- .genesis/LOOPS.md (freeze boundary enforcement)
- docs/04-harness-engineering/engineering-kernel.md