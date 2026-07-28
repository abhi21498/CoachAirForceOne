# CoachAirForceOne

**AI-Powered Coaching Platform for Air Force Personnel**  
Built with the **Harness Engineering Operating System (HEOS)** for traceable, explainable, continuously learning engineering.

---

## Vision
Deliver personalized, doctrine-grounded coaching to every Airman — from simulator debrief to mission after-action — with human-in-the-loop governance, full auditability, and continuous improvement baked into the engineering process itself.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Engineering Intent                      │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Engineering Kernel                       │
│  Intent Store │ Assumption Store │ Evidence Log │ ...      │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Core Harness Modules                     │
│  Signal Monitor → Prospect ID → Research → Outreach →      │
│  Human Review → Conversation Mgmt → Feedback/Learning →    │
│  Governance                                                 │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│              Organizational Extensions (Domain)             │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Running Systems                          │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Production Reality                       │
└─────────────────────────┬───────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                 Organizational Memory                       │
└─────────────────────────────────────────────────────────────┘
```

**8 Harnesses** orchestrated via the **Engineering Kernel** (Event Bus, Failure Intelligence, Regression Intelligence, Unknown Discovery, Knowledge Updater).

---

## Key Principles (HEOS)

| Principle | What It Means |
|-----------|---------------|
| **Model-Agnostic** | Swap LLM providers (OpenAI, Anthropic, local GGUF) without harness changes |
| **Domain-Agnostic** | Kernel & harness framework reusable for any engineering domain |
| **Technology-Agnostic** | Language, framework, infra independent; harnesses communicate via versioned event schemas |
| **Continuously Learning** | Every execution produces knowledge (ADRs, evidence, model updates) |
| **Self-Improving** | Failures, regressions, unknowns automatically feed organizational memory |

---

## Invariants (Non-Negotiable)

1. **Customer Trust** – No unauthorized exposure or coercive coaching
2. **Data Privacy & Classification** – FIPS encryption, label enforcement, no cross-label flow
3. **Human-in-the-Loop Mandatory** – No AI output reaches trainee without instructor approval
4. **Explainability** – Every AI artifact includes rationale, evidence refs, confidence
5. **Traceability** – Requirement → design → code → test → evidence → decision chain complete
6. **Modular Architecture** – Harnesses communicate ONLY via Kernel Event Bus
7. **Knowledge Capture** – Every loop produces ≥1 knowledge artifact
8. **Failure Learning** – Every failure produces FailureInsight with root cause & action
9. **Regression Prevention** – Previously fixed failures detected & auto-remediated
10. **Unknown Discovery** – Blind spots surfaced & ticketed within 24h
11. **Model Agnosticism** – Zero provider-specific code in harnesses
12. **Air-Gap Operability** – Zero runtime external calls
13. **Security by Default** – mTLS, Vault secrets, zero plaintext
14. **Immutable Audit Trail** – Append-only, hash-chained Kernel stores
15. **Graceful Degradation** – Single harness failure ≠ system failure

---

## Repository Structure

```
CoachAirForceOne/
├── .genesis/                    # Genesis spine (state mgmt)
│   ├── KICKOFF.md              # M1 kickoff & demo command
│   ├── CURRENT.md              # Rolling state (milestone, loop, decisions)
│   ├── PLAN.md                 # Full milestone plan (M1–M18)
│   ├── LOOPS.md                # Core loops (G0, L1–L4) & project loops
│   └── context-graph.json      # Project graph: artifacts, components, invariants
│
├── docs/                        # All documentation
│   ├── intent.md               # Project vision, success metrics, scope
│   ├── assumptions.md          # 20 assumptions with confidence & evidence links
│   ├── evidence.md             # 20+ evidence entries (immutable, hash-chained)
│   ├── invariants.md           # 15 invariants with enforcement & verification
│   └── 04-harness-engineering/ # HEOS methodology docs
│       ├── harness-catalog.md      # 8 harnesses detailed
│       ├── engineering-kernel.md   # Kernel modules & interaction
│       ├── failure-intelligence.md # FIE: detection → RCA → improvement
│       ├── regression-intelligence.md # RIE: baseline → detect → remediate
│       └── unknown-discovery.md    # UDE: horizon scan → ticket → learn
│
├── kernel/                      # Engineering Kernel implementation
│   ├── intent_store/
│   ├── assumption_store/
│   ├── evidence_log/
│   ├── reasoning_engine/
│   ├── decision_maker/
│   ├── knowledge_updater/
│   ├── service_registry/
│   ├── event_bus/
│   ├── failure_intelligence/
│   ├── regression_intelligence/
│   └── unknown_discovery/
│
├── harnesses/                   # 8 Core Harnesses
│   ├── signal_monitoring/
│   ├── prospect_identification/
│   ├── research/
│   ├── outreach_generation/
│   ├── human_review/
│   ├── conversation_management/
│   ├── feedback_learning/
│   └── governance/
│
├── tests/                       # Test suites (unit, integration, contract, invariant)
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── invariant/
│   └── acceptance/
│
├── scripts/                     # Automation & verification
│   ├── check_traceability.py
│   ├── check_invariants.py
│   ├── check_knowledge_capture.py
│   └── verify_evidence_chain.py
│
├── infra/                       # Infrastructure as Code
│   ├── docker/
│   ├── kubernetes/
│   └── terraform/
│
├── prompts/                     # Versioned prompt templates (per harness)
│   ├── signal_monitoring/
│   ├── research/
│   └── ...
│
├── data/                        # Data pipelines (ingestion, vector DB)
│   ├── ingest/
│   └── vector_db/
│
├── README.md                    # This file
├── LICENSE                      # MIT License
├── pyproject.toml               # Python project config
└── Makefile                     # Common commands
```

---

## Quick Start (Development)

> **Note**: Full air-gap deployment requires offline bundle. See `infra/airgap_bundle_spec.md`.

### Prerequisites
- Python 3.11+
- Docker / Podman
- Git + Git LFS
- Make

### Setup
```bash
# Clone with LFS
git lfs install
git clone <repo-url>
cd CoachAirForceOne

# Create venv & install deps
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Verify environment
make doctor
```

### Run Tests
```bash
# Unit tests
make test-unit

# Contract tests (schema compatibility)
make test-contract

# Invariant smoke tests
make test-invariant

# Full suite
make test
```

### Run Kernel Services (Local Dev)
```bash
# Start event bus + kernel services
make run-kernel

# Start individual harness (example)
make run-harness HARNESS=signal_monitoring
```

---

## Milestone Status (from `.genesis/CURRENT.md`)

| Milestone | Status | Description |
|-----------|--------|-------------|
| **M1** | 🟡 In Progress | Project Setup & Intent Capture |
| M2 | ⏳ Pending | Requirements & Use Cases |
| M3 | ⏳ Pending | Architectural Design (HLD) |
| M4 | ⏳ Pending | Low-Level Design (LLD) |
| M5 | ⏳ Pending | Engineering Kernel Implementation |
| M6–M13 | ⏳ Pending | 8 Harness Implementations |
| M14 | ⏳ Pending | Harness Wiring & E2E Integration |
| M15 | ⏳ Pending | API Facade (Optional) |
| M16 | ⏳ Pending | Verification & Acceptance Tests |
| M17 | ⏳ Pending | Knowledge Capture & Artifacts |
| M18 | ⏳ Pending | Final Review & Exit |

> See `.genesis/PLAN.md` for full milestone details, demo commands, freeze boundaries, and verification gates.

---

## Engineering Loops

We follow the **Genesis** loops:
- **G0** – Existence Pre-Flight (repo, tools, no blockers)
- **L1** – BUILD (TDD: test → code → refactor)
- **L2** – VERIFY (full suite, docs, DoD)
- **L3** – EXECUTE/DEPLOY (staging smoke test)
- **L4** – RELEASE (tag, notes, artifact)

Plus HEOS **Universal Harness Loop** per harness:
`Intent → Understand → Retrieve → Reason → Discover Unknowns → Challenge Assumptions → Generate Evidence → Evaluate → Decide → Verify → Implement → Observe → Knowledge Update → Improve`

See `.genesis/LOOPS.md` for details.

---

## Contributing

1. Read `.genesis/PLAN.md` and `.genesis/LOOPS.md`
2. All changes require ADR for invariants/assumptions/intent changes
3. Follow TDD: write failing test first
4. Run `make test` before PR
5. Invariant checks must pass: `make check-invariants`

---

## License

MIT License – see [LICENSE](LICENSE)

---

## Contact

**Program Office**: AFTC/CD  
**Engineering Lead**: Abhijeet Singh (Full Stack AI Engineer)  
**Methodology**: Harness Engineering Operating System (HEOS) + Genesis