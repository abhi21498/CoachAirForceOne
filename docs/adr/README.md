# ADR Index - Architecture Decision Records

## Overview
This directory contains Architecture Decision Records (ADRs) for the CoachAirForceOne project. ADRs capture significant architectural decisions with their context, alternatives considered, and consequences.

## ADR Status Table

| ADR | Title | Status | Date | Related |
|-----|-------|--------|------|---------|
| ADR-001 | Dual Operating Model (Genesis + HEOS) | Accepted | 2026-07-25 | .genesis/ |
| ADR-002 | Event Bus Architecture | Accepted | 2026-07-25 | kernel/event_bus.py |
| ADR-003 | Kernel Services Design | Accepted | 2026-07-25 | kernel/*.py |
| ADR-004 | Universal Harness Pipeline (14 Steps) | Accepted | 2026-07-25 | ADR-006 |
| ADR-005 | Hash-Chained Append-Only Storage | Accepted | 2026-07-25 | kernel/storage.py |
| ADR-006 | Universal Harness Pipeline (Detailed) | Accepted | 2026-07-25 | ADR-004 |
| ADR-007 | Freeze Boundaries via ADR | Accepted | 2026-07-25 | PLAN.md, LOOPS.md |
| ADR-008 | Real-Time Operational Evaluation Framework | Accepted | 2026-07-25 | evaluation-framework.md |

## ADR Governance

### When to Create an ADR
- Any decision affecting system-wide architecture
- Changes to frozen milestones (M1-M4 artifacts)
- Technology selection impacting multiple components
- Process changes affecting engineering methodology
- Decisions with significant trade-offs

### ADR Lifecycle
1. **Proposed** - Draft circulated for review
2. **Accepted** - Approved by technical lead; implemented
3. **Superseded** - Replaced by newer ADR (link to replacement)
4. **Deprecated** - No longer relevant; not implemented

### ADR Template
```markdown
# ADR-XXX: Title

## Status
Proposed | Accepted | Superseded | Deprecated

## Date
YYYY-MM-DD

## Context
What is the issue? What forces are at play?

## Decision
What was decided?

## Consequences
What are the positive and negative outcomes?

## Alternatives Considered
- Alternative 1: Pros/Cons
- Alternative 2: Pros/Cons

## Related
- ADR-XXX (supersedes/superseded by)
- Milestone/Artifact references
```

## Quick Reference

| If you are... | Check ADR... |
|---------------|--------------|
| Adding a new harness | ADR-004, ADR-006 |
| Changing EventBus topics | ADR-002 |
| Modifying kernel stores | ADR-003, ADR-005 |
| Changing freeze boundaries | ADR-007 |
| Adding evaluation criteria | ADR-008 |
| Selecting new technology | ADR-002, ADR-003, ADR-008 |

---

*Generated: 2026-07-29 | M17 Knowledge Capture Phase*