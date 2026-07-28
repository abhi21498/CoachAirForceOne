# Use Cases & User Stories

## Document Control
- **Version**: 1.0
- **Status**: Baseline (M2 Freeze)
- **Owner**: Systems Engineering / Product
- **Traceability**: Maps to `docs/requirements/requirements.md` and `docs/traceability.csv`

---

## 1. Actors

| Actor | Description | Harness Interaction |
|-------|-------------|---------------------|
| **Trainee (Airman)** | Student pilot/operator receiving coaching | Receives approved coaching via CMH; acknowledges actions |
| **Instructor Pilot (IP)** | Subject matter expert; reviews & approves AI coaching | Primary user of HRH; makes APPROVE/EDIT/REJECT decisions |
| **Supervisor IP** | Senior instructor; escalation target | Receives escalations from CMH; oversees IP workload |
| **Safety Officer** | Reviews safety-critical coaching; veto authority | GOVH policy author; reviews REJECT/ESCALATE |
| **System Administrator** | Deploys, monitors, maintains platform | Kernel ops; infra; not harness-facing |
| **Data/ML Engineer** | Curates models, prompts, vector DB | FLH model updates; OGH prompt versions |
| **Simulator System** | External telemetry producer | SMH input (gRPC) |
| **Biometric Gateway** | External sensor data aggregator | SMH input (BLE/MQTT) |
| **Debrief System (C2ISR)** | Post-mission outcome source | FLH input (REST) |
| **LMS** | Training management system | FLH outcome sync (batch) |

---

## 2. Use Cases

### UC-001: Ingest Multi-Source Telemetry
**Primary Actor**: Simulator System, Biometric Gateway  
**Goal**: Raw flight and physiological data enters the platform reliably  
**Preconditions**: ICD implemented; network connectivity (sim); BLE paired (bio)  
**Main Flow**:
1. Simulator streams entity state PDUs at 10Hz → SMH gRPC endpoint
2. Biometric Gateway streams HR/HRV/GSR at 10Hz → SMH MQTT endpoint
3. SMH validates schema, assigns correlation IDs, timestamps
4. SMH normalizes to internal SignalEvent proto
5. SMH publishes to Kernel Event Bus (`signal.raw`)
**Postconditions**: Events durable in Event Bus; trace_id propagated
**Exceptions**: 
- Simulator disconnect → SMH logs gap, FIE notified, continues with bio only
- Biometric dropout → SMH marks data_quality=DEGRADED, continues
**NFRs**: REQ-NFR-PERF-003, REQ-SMH-007, REQ-SMH-008

### UC-002: Detect Coaching-Relevant Signals
**Primary Actor**: Signal Monitoring Harness (automated)  
**Goal**: Identify deviations and stress markers warranting coaching  
**Preconditions**: UC-001 events flowing; anomaly models loaded  
**Main Flow**:
1. SMH consumes `signal.raw` stream
2. Flight anomaly detector: exceedance rules + ML model (isolation forest)
3. Physiological stress detector: HRV threshold + GSR peak detection
4. Fusion engine: combines flight + physio → unified severity (0-1)
5. SMH publishes `signal.detected` with severity, evidence_refs
**Postconditions**: Detectable events published; FIE baseline updated
**Exceptions**: Model inference failure → fallback to rule-only; FIE logs
**NFRs**: REQ-SMH-004, REQ-SMH-005, REQ-SMH-006

### UC-003: Identify Coaching Prospects
**Primary Actor**: Prospect Identification Harness (automated)  
**Goal**: Convert signals into ranked coaching candidates tied to competencies  
**Preconditions**: UC-002 events flowing; competency framework loaded  
**Main Flow**:
1. PIH consumes `signal.detected`
2. Maps each signal to AFH 36-2651 competency codes (NLP + rule)
3. Scores: operational_impact × confidence × recency
4. Deduplicates: same root cause within 30-min window → single prospect
5. Creates ProspectCandidate: {prospect_id, signal_ids, competency_codes, focus_area, evidence_refs, confidence, severity}
6. Publishes `prospect.candidate`
**Postconditions**: Ranked prospects available; no duplicates
**Exceptions**: No competency mapping → flag for SME review (UDE ticket)
**NFRs**: REQ-PIH-001 through REQ-PIH-005

### UC-004: Research Context for Prospect
**Primary Actor**: Research Harness (automated)  
**Goal**: Attach doctrinal evidence and historical precedent to each prospect  
**Preconditions**: UC-003 prospect available; vector DB indexed  
**Main Flow**:
1. RESH consumes `prospect.candidate`
2. Query vector DB: focus_area + competency_codes → top-k chunks
3. Query historical sorties: similar scenario + outcome → top-m
4. LLM summarizes: "Per AFMAN 11-217 Ch 3, steep turn bank angle..."
5. Creates ResearchPack: {prospect_id, doctrine_refs, historical_refs, summary, confidence, classification_markings}
6. Publishes `research.pack`
**Postconditions**: ResearchPack linked to prospect; all refs classified
**Exceptions**: Retrieval empty → pack marked INSUFFICIENT_EVIDENCE; UDE ticket
**NFRs**: REQ-RESH-001 through REQ-RESH-005

### UC-005: Generate Coaching Draft
**Primary Actor**: Outreach Generation Harness (automated)  
**Goal**: Produce personalized, explainable coaching draft  
**Preconditions**: UC-004 ResearchPack available; prompt templates versioned  
**Main Flow**:
1. OGH consumes `research.pack`
2. Selects prompt template by modality (text/drill/checklist) per IP preference
3. Renders prompt: prospect focus, research summary, trainee history
4. Calls Kernel LLM Adapter (model-agnostic)
5. Post-process: validates explainability fields, toxicity, classification
6. Creates OutreachDraft: {draft_id, prospect_id, modality, content, rationale, evidence_refs, confidence, suggested_delivery_time}
7. Publishes `outreach.draft`
**Postconditions**: Draft ready for human review; all contracts satisfied
**Exceptions**: LLM failure → retry with fallback model; FIE logs; if persistent → UDE
**NFRs**: REQ-OGH-001 through REQ-OGH-005

### UC-006: Human Review & Approval
**Primary Actor**: Instructor Pilot (IP)  
**Goal**: IP validates, edits, or rejects coaching before trainee sees it  
**Preconditions**: UC-005 draft in review queue; IP authenticated, RBAC=INSTRUCTOR  
**Main Flow**:
1. IP opens Review UI: sees draft + full provenance (signal→prospect→research→draft)
2. IP evaluates: content accuracy, tone, safety, classification
3. IP chooses:
   - **APPROVE** → emits `review.decision` {action: APPROVE, rationale, ip_id, timestamp}
   - **EDIT** → modifies content → re-validates via GOVH → emits `review.decision` {action: EDIT, modified_content, rationale...}
   - **REJECT** → emits `review.decision` {action: REJECT, rationale} → prospect closed
   - **DEFER** → emits `review.decision` {action: DEFER, reason, due_date}
4. On APPROVE/EDIT: draft advances to CMH for delivery
**Postconditions**: Decision recorded; audit trail complete; GOVH re-check on EDIT
**Exceptions**: IP session timeout → draft returns to queue; no auto-approve
**NFRs**: REQ-HRH-001 through REQ-HRH-006, INV-003

### UC-007: Deliver Coaching & Manage Conversation
**Primary Actor**: Conversation Management Harness (automated), Trainee  
**Goal**: Approved coaching reaches trainee; dialogue tracked to closure  
**Preconditions**: UC-006 APPROVE decision; CMH initialized  
**Main Flow**:
1. CMH creates ConversationThread: {thread_id, trainee_id, draft_id, state=PENDING_DELIVERY}
2. Delivers via designated channel (LMS message, simulator debrief UI, email)
3. Trainee acknowledges → state=ACKNOWLEDGED
4. If follow-up action (drill, re-read, simulator session): CMH creates ActionItem {due_date, owner}
5. CMH monitors: reminders at 24h, 48h overdue → escalation to Supervisor
6. On action completion: state=CLOSED; FLH notified for outcome capture
**Postconditions**: Thread closed with outcome; all transitions audited
**Exceptions**: Trainee unreachable → escalate after 48h; Safety Officer notified if safety-critical
**NFRs**: REQ-CMH-001 through REQ-CMH-005

### UC-008: Capture Outcomes & Learn
**Primary Actor**: Feedback & Learning Harness (automated), Debrief System, LMS  
**Goal**: Measure coaching effectiveness; update models/prompts  
**Preconditions**: UC-007 thread CLOSED; outcome data available  
**Main Flow**:
1. FLH ingests: sortie score, safety events, IP rating, trainee self-assessment
2. Computes reward: actual_outcome - predicted_outcome (per prospect)
3. Aggregates by: focus_area, modality, prompt_version, IP
5. If reward signal exceeds threshold (positive or negative):
   - Triggers prompt A/B test (FLH)
   - Triggers model fine-tune job (if configured)
   - Logs LearningEvent to Kernel Knowledge Updater
6. Knowledge Updater creates ADR / prompt version / model version
**Postconditions**: Learning cycle closed; knowledge artifacts produced
**Exceptions**: Outcome missing > 24h → synthetic placeholder; UDE ticket
**NFRs**: REQ-FLH-001 through REQ-FLH-005

### UC-009: Governance Enforcement (Cross-Cutting)
**Primary Actor**: Governance Harness (automated)  
**Goal**: All coaching artifacts comply with policy before trainee exposure  
**Preconditions**: Any harness emits output event  
**Main Flow**:
1. GOVH subscribes to all harness output topics
2. On `outreach.draft` / `review.decision` (EDIT) / `conversation.delivery`:
   - PII scan (Presidio)
   - Classification label check (no TS in SIPR)
   - Toxicity/bias scan (Perspective API local)
   - Rate limit check (per trainee/session)
3. On violation: emits `governance.action` {action: BLOCK/QUARANTINE/ESCALATE, reason, artifact_id}
4. On pass: emits `governance.cleared` → allows downstream processing
**Postconditions**: Zero policy violations reach trainee; audit log complete
**Exceptions**: GOVH unavailable → pipeline pauses (fail-closed); alert Safety
**NFRs**: REQ-GOVH-001 through REQ-GOVH-005

### UC-010: System Health & Observability
**Primary Actor**: System Administrator, Kernel (automated)  
**Goal**: Continuous visibility into pipeline health, invariants, performance  
**Main Flow**:
1. Each harness exposes `/health`, `/ready`, `/metrics` (Prometheus)
2. Kernel aggregates: invariant dashboards, FIE/RIE/UDE panels
3. Alerting: invariant violation → PagerDuty/Slack < 30s
4. Distributed traces: Jaeger/Tempo for every coaching cycle
5. Log aggregation: Loki/ELK with trace_id correlation
**NFRs**: REQ-NFR-OBS-001 through REQ-NFR-OBS-005

---

## 3. User Stories

### 3.1 Instructor Pilot (IP) Stories

| ID | Story | Acceptance Criteria | Use Case | Priority |
|----|-------|---------------------|----------|----------|
| US-IP-001 | As an IP, I want to see the full reasoning chain for each AI draft so I can trust it | UI shows signal → prospect → research → draft with clickable evidence refs | UC-006 | P0 |
| US-IP-002 | As an IP, I want to edit a draft and have it re-checked automatically | Edit → GOVH re-validates → only clean version proceeds | UC-006 | P0 |
| US-IP-003 | As an IP, I want to reject unsafe drafts with one click and mandatory note | REJECT button requires rationale; draft stops; Safety notified if critical | UC-006 | P0 |
| US-IP-004 | As an IP, I want my review queue prioritized by safety severity | Queue sorted: safety-critical first, then by prospect confidence | UC-006 | P1 |
| US-IP-005 | As an IP, I want to see trainee history inline with the draft | Side panel shows past threads, outcomes, action items for this trainee | UC-006 | P1 |

### 3.2 Supervisor IP Stories

| ID | Story | Acceptance Criteria | Use Case | Priority |
|----|-------|---------------------|----------|----------|
| US-SV-001 | As a Supervisor, I want to see overdue action items across my IPs | Dashboard: trainee, action, days overdue, assigned IP | UC-007 | P1 |
| US-SV-002 | As a Supervisor, I want to reassign stalled coaching threads | Reassign button → new IP notified; thread history preserved | UC-007 | P1 |

### 3.3 Safety Officer Stories

| ID | Story | Acceptance Criteria | Use Case | Priority |
|----|-------|---------------------|----------|----------|
| US-SF-001 | As a Safety Officer, I want to define governance policies as code | Rego/OPA rules in Git; hot-reload < 30s; audit trail | UC-009 | P0 |
| US-SF-002 | As a Safety Officer, I want to audit every blocked/quarantined item | Immutable log with hash chain; filter by rule, date, artifact | UC-009 | P0 |
| US-SF-003 | As a Safety Officer, I want role-based access enforced | RBAC matrix enforced at API + UI; no bypass | UC-006, UC-009 | P0 |

### 3.4 Data/ML Engineer Stories

| ID | Story | Acceptance Criteria | Use Case | Priority |
|----|-------|---------------------|----------|----------|
| US-ML-001 | As an ML Engineer, I want to A/B test prompt versions | FLH config: 50/50 split; auto-promote on significance | UC-008 | P2 |
| US-ML-002 | As an ML Engineer, I want to promote a new model via config only | Update model URI in ConfigMap; Kernel Adapter picks up < 30s | UC-005, INV-011 | P1 |

### 3.5 System Administrator Stories

| ID | Story | Acceptance Criteria | Use Case | Priority |
|----|-------|---------------------|----------|----------|
| US-SA-001 | As a SysAdmin, I want to deploy via offline bundle to air-gapped clusters | `make bundle` → tar → diode → `make load` → `make deploy` < 2 hrs | REQ-OPS-001 | P0 |
| US-SA-002 | As a SysAdmin, I want all config in GitOps | ArgoCD syncs cluster to Git; drift detection alerts | REQ-OPS-003 | P1 |

---

## 4. Traceability Summary

| Artifact | Location | Purpose |
|----------|----------|---------|
| Requirements | `docs/requirements/requirements.md` | 90+ functional + non-functional requirements |
| Use Cases | This document (Section 2) | 10 use cases covering full coaching loop |
| User Stories | This document (Section 3) | 14 stories across 5 actor types |
| Traceability Matrix | `docs/traceability.csv` | Requirement → Use Case → User Story → Test mapping |
| System Context | `docs/context/system-context.md` | C4 Level 1 diagram, actors, deployment topology |

---

## 5. Freeze Boundary (M2)

Post-M2, **all changes** to requirements, use cases, or user stories require:
1. Change Request (CR) with impact analysis
2. Updated traceability matrix (`docs/traceability.csv`)
3. CCB approval (Sponsor, Safety, Security, Engineering)
4. ADR if architectural impact

---

*End of Use Cases & User Stories Document*