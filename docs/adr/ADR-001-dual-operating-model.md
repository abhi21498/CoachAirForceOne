# ADR-001: Dual Operating Model (Genesis + HEOS)

## Status
Accepted

## Date
2026-07-25

## Context
The CoachAirForceOne project requires both project execution management (tracking milestones, state, loops) and engineering methodology control (harnesses, kernel, quality gates). These are distinct concerns that should be separable.

## Decision
Two operating models:
1. **Genesis** - Project execution spine: milestones, loops, state, freeze boundaries
2. **HEOS** (Harness Engineering Operating System) - Engineering methodology: harnesses, kernel, engines, quality gates

### Genesis Controls
- Milestone definitions and sequencing (M1-M18)
- Loop management (G0→L1→L2→L3→L4)
- State persistence (.genesis/CURRENT.md, PLAN.md, LOOPS.md, context-graph.json)
- Freeze boundaries and ADR governance
- KICKOFF.md, context-graph.json

### HEOS Controls
- Engineering Kernel (Intent/Assumption/Evidence stores, Reasoning/Decision/Knowledge engines, Service Registry, EventBus, Intelligence Engines)
- 8 Harnesses with Universal Pipeline (14 steps)
- Quality gates per milestone
- Organizational memory stack (10 layers)

### Interaction
```
Genesis → Intent → HEOS → Engine Kernel → Agent Workforce → Verification → Knowledge Update → Genesis State Update → Next Loop
```

## Consequences
- Clear separation: execution vs methodology
- Genesis can track without HEOS details; HEOS can evolve methodology without Genesis changes
- Freeze boundaries enforced at Genesis level; HEOS changes require ADR
- Dual tracking enables organizational learning (Genesis = what/when; HEOS = how/why)

## Alternatives Considered
| Alternative | Pros | Cons | Decision |
|-------------|------|------|----------|
| Single combined model | Simpler initially | Conflates execution with methodology; hard to change either | Rejected |
| Genesis only | Simple execution tracking | No engineering rigor enforcement | Rejected |
| HEOS only | Strong methodology | No project state/loop management | Rejected |

## Related
- .genesis/ directory structure
- PLAN.md milestone definitions
- LOOPS.md loop definitions
- docs/04-harness-engineering/engineering-kernel.md