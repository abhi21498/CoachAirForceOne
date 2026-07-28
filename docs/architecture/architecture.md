# Architecture Repository Index

## Overview
This document indexes all architectural artifacts for the CoachAirForceOne platform, organized per the Harness Engineering Operating System (HEOS) three-layer architecture:

| Layer | Responsibility | Artifacts |
|-------|----------------|-----------|
| **HLD** (High-Level Design) | WHAT exists, WHY, HOW components interact, WHERE information flows | System Context, HLD, Harness Interaction |
| **ERA** (Engineering Reasoning Architecture) | How every Harness thinks, unknown discovery, evidence evaluation, failure learning, organizational intelligence growth | ERA, Cognitive Architecture, Assumption/Evidence/Unknown/Failure Engines |
| **LLD** (Low-Level Design) | HOW each Harness is implemented: inputs, outputs, interfaces, state, memory, algorithms, verification, quality gates, knowledge updates | 8 Harness LLD specs (in `/lld/`) |

---

## Diagram Inventory

| # | File | Layer | Description | Mermaid Source |
|---|------|-------|-------------|----------------|
| 00 | `00_System_Context.drawio` | HLD | C4 Level 1: System Context - CoachAirForceOne in SIPRNet with all external actors & systems | ✅ Embedded |
| 01 | `01_HLD.drawio` | HLD | C4 Level 2: Container diagram - 8 Harnesses, Kernel, Event Bus, External Systems | ✅ Embedded |
| 02 | `02_ERA.drawio` | ERA | Universal Cognitive Architecture (11-step), Universal Harness Pipeline (14-step), Knowledge Classification (KK/KU/UK/UU), Cross-Cutting Engines | ✅ Embedded |
| 03 | `03_Engineering_Kernel.drawio` | ERA | Kernel internals: Data Stores, Reasoning Services, Intelligence Engines, Coordination Services | ✅ Embedded |
| 04 | `04_Knowledge_Flow.drawio` | ERA | Knowledge sources → Processing Pipeline → Engines → Sinks + Feedback Loops | ✅ Embedded |
| 05 | `05_Failure_Intelligence.drawio` | ERA | FIE: Detection → Classification → Impact → RCA → Assumption Violation → Synthesis → Improvement → Verification | ✅ Embedded |
| 06 | `06_Unknown_Discovery.drawio` | ERA | UDE: Horizon Scan → Misfit → Assumption Gap → Scenario Enum → Prioritize → Ticket → Learn → Feedback | ✅ Embedded |
| 07 | `07_Regression_Intelligence.drawio` | ERA | RIE: Baseline → Monitor → Alert → Correlate → Attribute → Remediate → Verify → Learn → Prevent | ✅ Embedded |
| 08 | `08_Organizational_Memory.drawio` | ERA | 10-Layer Memory Stack (Specs → Future Engineering) + Cross-Cutting Services + Feedback Loops | ✅ Embedded |
| 09 | `09_Harness_Interaction.drawio` | HLD | Pipeline Flow + Event Bus Subscriptions + Governance Cross-Cutting + Kernel Services + External Systems | ✅ Embedded |

---

## LLD Specifications (Low-Level Design)

Located in `/architecture/lld/`:

| Harness | LLD File | Status |
|---------|----------|--------|
| Signal Monitoring | `lld/Signal_Monitoring_Harness.drawio` | 📝 Planned (M4) |
| Prospect Identification | `lld/Prospect_Identification_Harness.drawio` | 📝 Planned (M4) |
| Research | `lld/Research_Harness.drawio` | 📝 Planned (M4) |
| Outreach Generation | `lld/Outreach_Generation_Harness.drawio` | 📝 Planned (M4) |
| Human Review | `lld/Human_Review_Harness.drawio` | 📝 Planned (M4) |
| Conversation Management | `lld/Conversation_Management_Harness.drawio` | 📝 Planned (M4) |
| Feedback/Learning | `lld/Feedback_Learning_Harness.drawio` | 📝 Planned (M4) |
| Governance | `lld/Governance_Harness.drawio` | 📝 Planned (M4) |

Each LLD must contain (per Problem Statement):
- Purpose & Responsibilities
- Inputs & Outputs (with schemas)
- Internal Components
- APIs / Interfaces
- State Machine
- Decision Flow
- Memory Model
- Quality Gates
- Failure Modes
- KK/KU/UK/UU Analysis
- Knowledge Produced
- Sequence Diagrams
- Activity Diagrams
- Final Success Criteria

---

## Viewing Diagrams

### Option 1: diagrams.net (Web)
1. Open https://app.diagrams.net/
2. File → Import From → Device → Select `.drawio` file

### Option 2: VS Code Extension
1. Install "Draw.io Integration" extension
2. Open `.drawio` files directly in VS Code

### Option 3: Mermaid Live Editor (for embedded Mermaid)
Copy the Mermaid code blocks from each `.drawio` file (they're embedded as XML) and paste into https://mermaid.live/edit/

---

## Architecture Decision Records (ADRs)

All architectural decisions are recorded as ADRs in `docs/adr/`:

| ADR | Title | Status | Related Diagrams |
|-----|-------|--------|------------------|
| ADR-001 | Human-in-the-Loop Mandatory | Accepted | 01_HLD, 09_Harness_Interaction |
| ADR-002 | Explainability Contract for All AI Outputs | Accepted | 01_HLD, 02_ERA, 03_Engineering_Kernel |
| ADR-003 | Customer Trust Model | Accepted | 05_Failure_Intelligence, 09_Harness_Interaction |
| ADR-004 | Traceability as First-Class Requirement | Accepted | 04_Knowledge_Flow, 08_Organizational_Memory |
| ADR-005 | Classification Label Enforcement | Accepted | 01_HLD, 09_Harness_Interaction |
| ADR-006 | Modular Architecture: Event Bus Only | Accepted | 01_HLD, 09_Harness_Interaction |
| ADR-007 | Knowledge Capture Per Loop | Accepted | 04_Knowledge_Flow, 08_Organizational_Memory |
| ADR-008 | Failure Intelligence Engine | Accepted | 05_Failure_Intelligence |
| ADR-009 | Regression Intelligence Engine | Accepted | 07_Regression_Intelligence |
| ADR-010 | Unknown Discovery Engine | Accepted | 06_Unknown_Discovery |
| ADR-011 | Model Agnosticism via LLM Adapter | Accepted | 03_Engineering_Kernel |
| ADR-012 | Air-Gap Operability | Accepted | 01_HLD |
| ADR-013 | Zero Trust / mTLS | Accepted | 01_HLD |
| ADR-014 | Immutable Audit Trail (Hash Chain) | Accepted | 04_Knowledge_Flow, 08_Organizational_Memory |
| ADR-015 | Graceful Degradation / Circuit Breaker | Accepted | 01_HLD, 09_Harness_Interaction |

---

## Conformance Checklist (Per Problem Statement)

### HLD Requirements ✅
- [x] WHAT exists? → `00_System_Context.drawio`, `01_HLD.drawio`
- [x] WHY does it exist? → `intent.md`, `02_ERA.drawio` (Cognitive Architecture)
- [x] HOW do components interact? → `01_HLD.drawio`, `09_Harness_Interaction.drawio`
- [x] WHERE does information flow? → `04_Knowledge_Flow.drawio`, `09_Harness_Interaction.drawio`
- [x] HLD never describes implementation → All HLD/ERA diagrams are abstract

### ERA Requirements ✅
- [x] How should every Harness think? → `02_ERA.drawio` (Universal Cognitive Architecture, 11 steps)
- [x] How should unknowns be discovered? → `06_Unknown_Discovery.drawio`
- [x] How should evidence be evaluated? → `02_ERA.drawio` (Evidence Engine), `04_Knowledge_Flow.drawio`
- [x] How should failures improve the system? → `05_Failure_Intelligence.drawio`
- [x] How should organizational intelligence grow? → `04_Knowledge_Flow.drawio`, `08_Organizational_Memory.drawio`

### LLD Requirements (M4 Target)
- [ ] Purpose & Responsibilities
- [ ] Inputs & Outputs (schemas)
- [ ] Internal Components
- [ ] APIs / Interfaces
- [ ] State Machine
- [ ] Decision Flow
- [ ] Memory Model
- [ ] Quality Gates
- [ ] Failure Modes
- [ ] KK/KU/UK/UU Analysis
- [ ] Knowledge Produced
- [ ] Sequence Diagrams
- [ ] Activity Diagrams
- [ ] Final Success Criteria

### Overall Architecture Requirements ✅
- [x] Model Agnostic → ADR-011, Kernel LLM Adapter
- [x] Domain Agnostic → ERA/HLD reusable for any domain
- [x] Technology Agnostic → Language/framework independent, Event Bus schemas
- [x] Continuously Learning → FIE, RIE, UDE, Knowledge Updater
- [x] Self Improving → Preventive rules, baseline updates, assumption confidence tracking

---

## Navigation Guide

| If you need... | Start here |
|----------------|------------|
| Understand system boundaries | `00_System_Context.drawio` |
| Understand component topology | `01_HLD.drawio` |
| Understand harness thinking process | `02_ERA.drawio` |
| Understand kernel internals | `03_Engineering_Kernel.drawio` |
| Understand knowledge lifecycle | `04_Knowledge_Flow.drawio` |
| Understand failure handling | `05_Failure_Intelligence.drawio` |
| Understand unknown discovery | `06_Unknown_Discovery.drawio` |
| Understand regression prevention | `07_Regression_Intelligence.drawio` |
| Understand organizational learning | `08_Organizational_Memory.drawio` |
| Understand harness event flow | `09_Harness_Interaction.drawio` |

---

## Version Control

All diagrams are version-controlled in Git. Changes require:
1. Update diagram
2. Update this index if new diagrams added
3. Create ADR if architectural impact
4. Update traceability matrix (`docs/traceability.csv`)

---

*End of Architecture Repository Index*