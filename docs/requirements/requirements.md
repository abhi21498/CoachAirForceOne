# Functional & Non-Functional Requirements

## Document Control
- **Version**: 1.0
- **Status**: Baseline (M2 Freeze)
- **Owner**: Systems Engineering
- **Review**: AFTC/CD, Safety, Security
- **Traceability**: Each requirement maps to Use Cases (UC-XXX) and User Stories (US-XXX) in `docs/usage-case.md` and traceability matrix `docs/traceability.xlsx`

---

## 1. Functional Requirements

### 1.1 Signal Monitoring Harness (SMH)

| ID | Requirement | Priority | Source | Acceptance Criteria |
|----|-------------|----------|--------|---------------------|
| REQ-SMH-001 | Ingest simulator telemetry via gRPC (protobuf schema per ICD) | P0 | UC-001 | 100% message parse success on golden set |
| REQ-SMH-002 | Ingest biometric sensor data (HR, HRV, GSR) via BLE gateway | P1 | UC-001 | ≥ 95% packet capture at 10 Hz |
| REQ-SMH-003 | Normalize heterogeneous streams to internal SignalEvent schema | P0 | UC-001 | Schema validation 100% pass |
| REQ-SMH-004 | Detect anomalous flight parameters (exceedance, deviation, loss of control) | P0 | UC-002 | Recall ≥ 95% on labeled anomaly set; precision ≥ 90% |
| REQ-SMH-005 | Detect physiological stress markers (HRV drop, GSR spike) | P1 | UC-002 | Correlation ≥ 0.8 with instructor-annotated stress events |
| REQ-SMH-006 | Fuse multi-source signals into unified event with severity score | P0 | UC-002 | Severity calibration: instructor agreement ≥ 85% |
| REQ-SMH-007 | Publish SignalEvent to Kernel Event Bus within 200ms of ingest | P0 | UC-003 | p99 latency < 200ms under 10x load |
| REQ-SMH-008 | Handle sensor dropout gracefully (mark data quality, continue) | P1 | UC-004 | No cascade failure; FIE logs data quality event |

### 1.2 Prospect Identification Harness (PIH)

| ID | Requirement | Priority | Source | Acceptance Criteria |
|----|-------------|----------|--------|---------------------|
| REQ-PIH-001 | Score SignalEvents against competency framework (AFH 36-2651) | P0 | UC-003 | Mapping coverage 100% of competencies |
| REQ-PIH-002 | Rank prospects by operational impact × confidence | P0 | UC-003 | Top-5 recall ≥ 90% on historical data |
| REQ-PIH-003 | Generate ProspectCandidate with focus area, evidence refs, confidence | P0 | UC-003 | All required fields populated per schema |
| REQ-PIH-004 | Suppress duplicates within configurable time window | P1 | UC-003 | 0 duplicate prospects for same root cause |
| REQ-PIH-005 | Publish ProspectCandidate to Event Bus | P0 | UC-004 | Schema validation 100% pass |

### 1.3 Research Harness (RESH)

| ID | Requirement | Priority | Source | Acceptance Criteria |
|----|-------------|----------|--------|---------------------|
| REQ-RESH-001 | Retrieve relevant doctrine/SOP chunks for ProspectCandidate focus area | P0 | UC-005 | Precision@5 ≥ 0.75 on gold QA set |
| REQ-RESH-002 | Retrieve relevant historical sorties (similar scenario, outcome) | P1 | UC-005 | nDCG@10 ≥ 0.7 |
| REQ-RESH-003 | Summarize retrieved chunks into ResearchPack with citations | P0 | UC-005 | Faithfulness score ≥ 0.8 (LLM self-check) |
| REQ-RESH-004 | Include classification markings in all retrieved content | P0 | UC-006 | 100% passages carry correct banner marking |
| REQ-RESH-005 | Publish ResearchPack to Event Bus | P0 | UC-006 | Schema validation 100% pass |

### 1.4 Outreach Generation Harness (OGH)

| ID | Requirement | Priority | Source | Acceptance Criteria |
|----|-------------|----------|--------|---------------------|
| REQ-OGH-001 | Generate personalized coaching draft from ProspectCandidate + ResearchPack | P0 | UC-007 | 100% drafts have all required fields |
| REQ-OGH-002 | Include: specific maneuver, doctrine reference, corrective action, confidence | P0 | UC-007 | Expert review: ≥ 85% actionable without edit |
| REQ-OGH-003 | Support multiple modalities: text, structured drill, checklist | P1 | UC-007 | Modality selection matches instructor preference ≥ 80% |
| REQ-OGH-004 | Enforce explainability contract (rationale, evidence_refs, confidence) | P0 | INV-004 | Schema validation 100% pass |
| REQ-OGH-005 | Publish OutreachDraft to Event Bus | P0 | UC-008 | Schema validation 100% pass |

### 1.5 Human Review Harness (HRH)

| ID | Requirement | Priority | Source | Acceptance Criteria |
|----|-------------|----------|--------|---------------------|
| REQ-HRH-001 | Present OutreachDraft with full provenance (signal → prospect → research → draft) | P0 | UC-009, INV-003 | UI shows complete trace for 100% drafts |
| REQ-HRH-002 | Capture decision: APPROVE / EDIT / REJECT / DEFER with mandatory rationale | P0 | UC-009, INV-003 | 0 decisions without rationale |
| REQ-HRH-003 | On EDIT: re-validate through Governance Harness before release | P0 | UC-009, INV-003 | Governance re-check logged |
| REQ-HRH-004 | On APPROVE: emit ReviewDecision event with instructor ID, timestamp | P0 | UC-010 | Event Bus schema validation 100% |
| REQ-HRH-005 | Enforce role-based access (Instructor, Supervisor, Safety Officer) | P0 | UC-011, INV-001 | RBAC matrix 100% enforced |
| REQ-HRH-006 | Decision latency target: median < 5 min, p95 < 15 min | P1 | UC-009 | Measured in staging |

### 1.6 Conversation Management Harness (CMH)

| ID | Requirement | Priority | Source | Acceptance Criteria |
|----|-------------|----------|--------|---------------------|
| REQ-CMH-001 | Thread multiple coaching interactions per trainee per sortie | P0 | UC-012 | 100% threads correctly associated |
| REQ-CMH-002 | Track state: PENDING_REVIEW → APPROVED → DELIVERED → ACKNOWLEDGED → CLOSED | P0 | UC-012 | State machine 100% valid transitions |
| REQ-CMH-003 | Schedule follow-up actions (drill, re-read, simulator session) | P1 | UC-013 | 100% follow-ups have due date + owner |
| REQ-CMH-004 | Send reminders for overdue actions | P1 | UC-013 | 100% overdue → reminder within 1 hr |
| REQ-CMH-005 | Escalate to Supervisor if no action after 2 reminders | P1 | UC-013 | Escalation event fired correctly |

### 1.7 Feedback & Learning Harness (FLH)

| ID | Requirement | Priority | Source | Acceptance Criteria |
|----|-------------|----------|--------|---------------------|
| REQ-FLH-001 | Ingest post-mission outcomes (score, safety events, instructor rating) | P0 | UC-014 | 100% sorties have outcome within 24h |
| REQ-FLH-002 | Compute reward signal: Δ performance vs. predicted | P0 | UC-014 | Correlation with expert assessment ≥ 0.7 |
| REQ-FLH-003 | Trigger model/prompt update when reward signal exceeds threshold | P1 | UC-015 | Update triggered within 1 hr of threshold breach |
| REQ-FLH-004 | Log LearningEvent to Kernel Knowledge Updater | P0 | UC-015, INV-007 | 100% updates produce KnowledgeArtifact |
| REQ-FLH-005 | Support A/B testing of prompt versions | P2 | UC-015 | Framework operational; 50/50 split configurable |

### 1.8 Governance Harness (GOVH)

| ID | Requirement | Priority | Source | Acceptance Criteria |
|----|-------------|----------|--------|---------------------|
| REQ-GOVH-001 | Screen all OutreachDraft for PII, classified data, profanity, bias | P0 | INV-001, INV-002, INV-003 | 100% detection on red-team set; FP < 0.5% |
| REQ-GOVH-002 | Enforce classification boundary: no TS/SCI content in SIPR deployment | P0 | INV-002 | 0 cross-label flows in penetration test |
| REQ-GOVH-003 | Rate-limit coaching deliveries per trainee per session | P1 | INV-001 | Configurable limit enforced |
| REQ-GOVH-004 | Audit log every governance decision with hash chain | P0 | INV-014 | Log integrity verified on every read |
| REQ-GOVH-005 | Support policy-as-code: Rego/OPA rules hot-reloadable | P1 | INV-006 | Rule change → enforcement < 30s |

---

## 2. Non-Functional Requirements

### 2.1 Performance & Scalability

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| REQ-NFR-PERF-001 | End-to-end coaching cycle latency (excl. human review) | p95 < 30s | Event Bus timestamps |
| REQ-NFR-PERF-002 | Concurrent active trainees supported | 5,000 | Load test |
| REQ-NFR-PERF-003 | Signal ingestion throughput | 100k events/sec | Load test |
| REQ-NFR-PERF-004 | Event Bus publish latency | p99 < 10ms | Integration test |
| REQ-NFR-PERF-005 | LLM inference latency (local 7B model) | p95 < 2s | Benchmark on target GPU |
| REQ-NFR-PERF-006 | Vector DB query latency (RAG) | p95 < 100ms | Benchmark |

### 2.2 Availability & Reliability

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| REQ-NFR-AVL-001 | System uptime (coaching pipeline) | ≥ 99.5% | Monthly SLA report |
| REQ-NFR-AVL-002 | Graceful degradation: single harness failure | No cascade | Chaos test |
| REQ-NFR-AVL-003 | Recovery time objective (RTO) | < 5 min | DR drill |
| REQ-NFR-AVL-004 | Recovery point objective (RPO) | 0 (event bus durable) | Event Bus config |

### 2.3 Security & Compliance

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| REQ-NFR-SEC-001 | Encryption at rest (AES-256-GCM) | 100% data stores | STIG scan |
| REQ-NFR-SEC-002 | Encryption in transit (TLS 1.3, FIPS) | 100% connections | Network scan |
| REQ-NFR-SEC-003 | Mutual TLS between all services | 100% service mesh | Istio config audit |
| REQ-NFR-SEC-004 | Secrets management (Vault/SealedSecrets) | 0 plaintext secrets | Secret scan |
| REQ-NFR-SEC-005 | Classification label enforcement | 100% artifacts labeled | Governance test |
| REQ-NFR-SEC-006 | Air-gap runtime: zero external calls | 0 egress connections | Network namespace audit |
| REQ-NFR-SEC-007 | FIPS 140-2 validated crypto modules | All crypto ops | Module certification |

### 2.4 Observability

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| REQ-NFR-OBS-001 | Structured JSON logs with trace_id | 100% log lines | Log audit |
| REQ-NFR-OBS-002 | Distributed tracing (OpenTelemetry) | 100% requests traced | Trace completeness |
| REQ-NFR-OBS-003 | Prometheus metrics for all invariants | 15 invariants covered | Metric registry |
| REQ-NFR-OBS-004 | Health/readiness endpoints per service | 100% services | K8s probe config |
| REQ-NFR-OBS-005 | Alert on invariant violation | < 30s detection | Alert test |

### 2.5 Maintainability & Extensibility

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| REQ-NFR-MNT-001 | New harness addable without Kernel modification | 100% | Architecture review |
| REQ-NFR-MNT-002 | Model swap via config only (no code change) | 100% | INV-011 test |
| REQ-NFR-MNT-003 | Prompt template versioning & rollback | Git history | Prompt repo audit |
| REQ-NFR-MNT-004 | Schema evolution: backward compatible | 100% contract tests | Schemathesis |

### 2.6 Usability & Human Factors

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| REQ-NFR-USR-001 | Instructor review UI: decision in ≤ 5 clicks | 100% common tasks | Usability test |
| REQ-NFR-USR-002 | Explainability panel shows rationale + evidence | 100% drafts | UI audit |
| REQ-NFR-USR-003 | Accessibility (WCAG 2.1 AA) | Full compliance | Axe scan |
| REQ-NFR-USR-004 | Multi-language ready (i18n framework) | Framework in place | Code review |

---

## 3. Interface Requirements

| ID | Interface | Protocol | Schema | Versioning |
|----|-----------|----------|--------|------------|
| REQ-IF-001 | Simulator → SMH | gRPC | Protobuf (ICD) | Semantic |
| REQ-IF-002 | Biometric Gateway → SMH | MQTT/JSON | JSON Schema | Semantic |
| REQ-IF-003 | Kernel Event Bus (internal) | NATS / Redis Streams | Avro / JSON Schema | Semantic |
| REQ-IF-004 | LLM Adapter (Kernel) | HTTP (OpenAI-compatible) | OpenAI API spec | Configurable |
| REQ-IF-005 | Vector DB (RAG) | gRPC | Qdrant/Weaviate API | Semantic |
| REQ-IF-005 | HRH UI → Kernel | REST + WebSocket | OpenAPI 3.0 | Semantic |
| REQ-IF-006 | Debrief System → FLH | REST (mTLS) | OpenAPI 3.0 | Semantic |
| REQ-IF-007 | LMS → FLH (outcomes) | Batch (SFTP) / REST | CSV / JSON | Monthly |

---

## 4. Data Requirements

| ID | Data Category | Retention | Classification | Backup |
|----|---------------|-----------|----------------|--------|
| REQ-DATA-001 | Simulator telemetry (raw) | 90 days | SECRET//SIPR | Daily |
| REQ-DATA-002 | Biometric data | 30 days | SECRET//SIPR | Daily |
| REQ-DATA-003 | Coaching artifacts (drafts, decisions) | 7 years | SECRET//SIPR | Continuous |
| REQ-DATA-004 | Model weights & prompts | Indefinite | UNCLASS | Git LFS |
| REQ-DATA-005 | Audit / governance logs | 10 years | SECRET//SIPR | Immutable |
| REQ-DATA-006 | Trainee performance outcomes | 7 years | SECRET//SIPR | Continuous |

---

## 5. Operational Requirements

| ID | Requirement | Detail |
|----|-------------|--------|
| REQ-OPS-001 | Deployable via offline bundle (Docker images + models + config) | Air-gap install < 2 hrs |
| REQ-OPS-002 | Rolling updates with zero downtime | Blue/green or canary |
| REQ-OPS-003 | Configuration via GitOps (ArgoCD/Flux) | All config in Git |
| REQ-OPS-004 | Disaster recovery runbook tested quarterly | RTO < 5 min, RPO = 0 |
| REQ-OPS-005 | Log aggregation & retention per STIG | 90 days hot, 10 years cold |

---

## 6. Requirement Attributes

Each requirement carries:
- **ID**: Unique identifier (REQ-<DOMAIN>-<NNN>)
- **Priority**: P0 (must have), P1 (should have), P2 (nice to have)
- **Source**: Use Case, Invariant, Stakeholder, Regulation
- **Verification Method**: Test, Analysis, Inspection, Demonstration
- **Status**: Draft → Reviewed → Baselined → Verified → Closed

---

## 7. Change Control

Post-M2 freeze, all requirement changes require:
1. Change Request (CR) with impact analysis
2. Traceability update (matrix, use cases, tests)
3. CCB approval (Sponsor, Safety, Security, Engineering)
4. ADR if architectural impact

---

*End of Requirements Document*