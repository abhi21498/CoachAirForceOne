# Engineering Kernel

The **Engineering Kernel** is the immutable core of the Harness Engineering Operating System (HEOS). It provides the shared services, data stores, and coordination mechanisms that all harnesses depend on while remaining completely agnostic to the specific domain (here: Air Force coaching). The kernel enforces the system’s invariants, guarantees traceability, and enables the universal harness pipeline.

---

## Core Modules

| Module | Responsibility | Key Interfaces | Persistence |
|--------|----------------|----------------|-------------|
| **Intent Store** | Holds the immutable project intent (vision, success metrics, stakeholder priorities). | `get_intent() → IntentRecord`<br>`record_intent(intent: IntentRecord)` | Append‑only log (immutable after freeze). |
| **Assumption Store** | Records explicit assumptions (technical, environmental, business) with confidence levels and evidence links. | `add_assumption(a: Assumption)`<br>`get_assumptions(filter) → List[Assumption]`<br>`update_confidence(id, new_conf)` | Versioned table; each change creates an immutable revision. |
| **Evidence Log** | Captures every piece of evidence gathered by harnesses (experiment results, measurements, expert opinions). | `log_evidence(e: EvidenceRecord)`<br>`query_evidence(predicate) → List[EvidenceRecord]` | Append‑only, cryptographically signed entries. |
| **Reasoning Engine** | Executes symbolic and probabilistic reasoning over assumptions, evidence, and intent to generate hypotheses and trade‑off analyses. | `infer(context) → List[Hypothesis]`<br>`evaluate(hypothesis) → Score` | Stateless; pulls from stores as needed. |
| **Decision Maker** | Converts ranked hypotheses into concrete decisions, respecting invariants and quality‑gate thresholds. | `decide(hypotheses) → DecisionRecord` | Writes decision to **Decision Log** (append‑only). |
| **Knowledge Updater** | Integrates validated decisions, outcomes, and learned patterns into the Organizational Knowledge Base (ADRs, model updates, process changes). | `integrate(decision: DecisionResult)` | Updates **Knowledge Base** (immutable append). |
| **Service Registry** | Central catalogue of harness services (endpoints, event schemas, version, health‑check). | `register_service(meta)`<br>`discover_service(name, version) → Endpoint` | Consistent hash‑ring; updates trigger compatibility tests. |
| **Event Bus** | Internal publish‑subscribe backbone; all harnesses emit and consume strongly‑typed events (SignalEvent, ProspectCandidate, etc.). | `publish(topic, event)`<br>`subscribe(topic, handler)` | Persistent log for replay/audit; configurable retention. |
| **Failure Intelligence Engine** | Captures, classifies, and analyses failures; extracts root‑cause hypotheses and updates preventive measures. | `record_failure(f: FailureRecord)`<br>`get_insights() → List[Insight]` | Append‑only failure log; feeds Knowledge Updater. |
| **Regression Intelligence Engine** | Detects regressions by comparing current behavior against baselines; recommends roll‑out guards or mitigation. | `check_regression(metric_series) → Boolean` | Stores baseline metrics; runs nightly diff jobs. |
| **Unknown Discovery Engine** | Flags knowledge gaps (Unknown Unknowns → Known Unknowns) and spawns spikes or research tasks. | `flag_unknown(context) → UnknownTicket` | Ticket store linked to backlog. |
| **Organizational Memory Interface** | Provides read‑only access to accumulated ADRs, lessons learned, process improvements, and metric trends for all harnesses. | `get_knowledge(topic) → KnowledgeArtifact` | Immutable log (append‑only). |

---

## Interaction Model

1. **Intent → Assumptions → Evidence → Reasoning → Decision → Knowledge Update** forms the core **Universal Harness Pipeline** (see `docs/04-harness-engineering/universal-harness-loop.md`).  
2. Each harness, upon activation, reads the **Intent Store** to align its goal, consults the **Assumption Store** for context, logs observations to the **Evidence Log**, invokes the **Reasoning Engine** for hypothesis generation, and forwards results to the **Decision Maker**.  
3. Decisions are written to the **Decision Log** and then handed to the **Knowledge Updater**, which may update model weights, prompt templates, SOPs, or spawn ADRs.  
4. All interactions are mediated via the **Event Bus**; harnesses subscribe to relevant topics (e.g., `SignalEvent`, `ResearchReady`) and publish outcomes (`DecisionMade`, `LearningEvent`).  
5. The **Service Registry** guarantees that a harness can discover the latest compatible version of any other harness or external API, ensuring loose coupling and independent deployability.  
6. **Failure Intelligence**, **Regression Intelligence**, and **Unknown Discovery** run as background observers on the event bus and logs, feeding insights back into the Knowledge Updater to drive continuous improvement.  

---

## Quality Gates & Invariants Enforced by the Kernel

- **Immutability of Intent & Assumptions after Freeze:** Any change requires an Architecture Decision Record (ADR) and increments the version stored in the Intent/Assumption stores.  
- **Evidence Integrity:** Each evidence entry is signed with a project‑wide key; tampering invalidates the chain and triggers a failure event.  
- **Decision Traceability:** Every DecisionRecord references the exact evidence IDs, assumption versions, and hypothesis scores used.  
- **Invariant Guard:** The Decision Maker consults the **Invariant Store** (a hardened view of the Invariants Document) before finalizing a decision; violations are routed to the Failure Intelligence Engine.  
- **Auditability:** The Event Bus and all append‑only logs are write‑once, enabling full forensic replay of any execution path.  

---

## Extensibility

New harnesses are added by:

1. Defining the event schemas they consume/produce.  
2. Registering a service entry in the **Service Registry** (including version and health‑check endpoint).  
3. Implementing the **Universal Harness Pipeline** logic, calling into the Kernel modules via the provided SDK (or direct API).  
4. Adding unit‑ and contract‑tests that validate against the Kernel’s interfaces.  

Because the Kernel never contains domain‑specific logic, adding a new harness (e.g., a **Mission Planning Harness**) does not require kernel changes—only registration and adherence to the event contracts.

--- 

*End of Engineering Kernel documentation.*