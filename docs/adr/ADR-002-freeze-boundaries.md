# ADR-002: Freeze Boundaries via ADR

## Status
Accepted

## Date
2026-07-25

## Context
Milestone artifacts need freeze boundaries to prevent uncontrolled changes that could invalidate verification and traceability.

## Decision
Freeze boundaries at key milestones:
- **M1**: Intent, assumptions, evidence, invariants frozen
- **M2**: Requirements frozen
- **M3**: HLD structure frozen
- **M4**: LLD specs frozen
- **M5-M13**: Harness interfaces frozen per milestone
- **M14**: Interaction contracts frozen
- **M15**: API contract frozen
- **M16**: Acceptance criteria frozen
- **M17**: Knowledge artifacts immutable
- **M18**: Project complete

All changes to frozen artifacts require an ADR with impact analysis.

## Consequences
- Traceability maintained from requirements to implementation
- Verification gates meaningful (can't move goalposts)
- Change control process established via ADR
- ADR-001 governs the ADR process itself

## Alternatives Considered
- Git tags only: Rejected - no rationale capture
- Branch protection only: Rejected - no decision documentation
- No freeze: Rejected - invalidates verification

## Related
- PLAN.md: Freeze boundary table
- ADR-001: Dual operating model