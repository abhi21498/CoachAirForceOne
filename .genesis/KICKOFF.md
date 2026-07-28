# KICKOFF.md

## M1: Project Setup and Intent Capture

**Demo Command (Exact):**
```bash
ls -la .genesis/KICKOFF.md .genesis/CURRENT.md .genesis/PLAN.md .genesis/LOOPS.md .genesis/context-graph.json docs/04-harness-engineering/harness-catalog.md docs/04-harness-engineering/engineering-kernel.md docs/04-harness-engineering/failure-intelligence.md docs/04-harness-engineering/regression-intelligence.md docs/04-harness-engineering/unknown-discovery.md
```

**Freeze Boundary:**
After this milestone, the intent, assumptions, evidence, invariants, and operating model definitions must not be changed without going through the formal change control process (i.e., a new Architecture Decision Record - ADR).

**Verifier Checklist:**
- [ ] All listed files exist and are non‑empty.
- [ ] `.genesis/KICKOFF.md` contains the kickoff description for M1.
- [ ] `.genesis/CURRENT.md` tracks the initial state (M1, Loop: G0 → L1).
- [ ] `.genesis/PLAN.md` lists milestones with demo commands, freeze boundaries, and assigned skills.
- [ ] `.genesis/LOOPS.md` defines the core loop primitives (G0, L1, L2, L3, L4) and project‑specific loops.
- [ ] `.genesis/context-graph.json` captures the project context graph (nodes, edges, invariants).
- [ ] `docs/04-harness-engineering/harness-catalog.md` catalogs the eight harnesses.
- [ ] `docs/04-harness-engineering/engineering-kernel.md` describes the Engineering Kernel.
- [ ] `docs/04-harness-engineering/failure-intelligence.md` describes the Failure Intelligence Engine.
- [ ] `docs/04-harness-engineering/regression-intelligence.md` describes the Regression Intelligence Engine.
- [ ] `docs/04-harness-engineering/unknown-discovery.md` describes the Unknown Discovery Engine.

**Next Step:**
Once the demo command succeeds and the checklist is complete, proceed to M2 (Define Requirements and Use Cases).