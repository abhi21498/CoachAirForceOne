# ADR-004: Universal Harness Pipeline (14-Step)

## Status
Accepted

## Date
2026-07-25

## Context
All 8 harnesses must follow a consistent engineering pipeline to ensure traceability, verification, and organizational learning.

## Decision
Universal Harness Pipeline (14 steps):
1. **Intent** - Define purpose and success criteria
2. **Understanding** - Analyze inputs and context
3. **Evidence** - Gather and validate evidence
4. **Reasoning** - Apply kernel reasoning engine
5. **Decision** - Kernel decision maker produces decision
6. **Implementation** - Execute harness-specific logic
7. **Observation** - Monitor outputs and effects
8. **Knowledge Update** - Update kernel knowledge base
9. **Intent Update** - Refine intent based on learning
10. **Assumption Update** - Update assumption confidence
11. **Evidence Log** - Record new evidence
12. **Failure Intelligence** - Capture failure patterns
13. **Regression Check** - Verify no regressions
14. **Collaboration** - Enable human-AI collaboration points

## Consequences
- All harnesses traceable to common pipeline
- Kernel integration points standardized (Intent/Assumption/Evidence stores, Reasoning Engine, Decision Maker, Knowledge Updater)
- Failure/Regression/Unknown intelligence engines invoked consistently
- Collaboration gates for human review

## Alternatives Considered
- Per-harness custom pipelines: Rejected - no organizational learning
- Fewer steps: Rejected - misses critical verification gates

## Related
- docs/04-harness-engineering/harness-catalog.md
- docs/04-harness-engineering/engineering-kernel.md