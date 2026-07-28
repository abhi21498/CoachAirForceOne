# Assumptions Document

## Categorization
Each assumption tagged: **Technical (T)**, **Business/Operational (B)**, **Environmental (E)**, **Data (D)**, **Organizational (O)**.  
Confidence: **High (H)** / **Medium (M)** / **Low (L)**.  
Evidence Link: References `docs/evidence.md` entries.

---

## Assumptions Register

| ID | Assumption | Category | Confidence | Evidence Ref | Status | Notes |
|----|------------|----------|------------|--------------|--------|-------|
| ASSUM-001 | Python 3.11+ runtime available on target platforms | T | H | EV-001 | Validated | Verified in M5 kernel setup |
| ASSUM-002 | LLM inference accessible via standardized API (OpenAI-compatible) | T | H | EV-002 | Validated | Supports local (llama.cpp) & remote |
| ASSUM-003 | Simulator telemetry outputs structured JSON over gRPC/TCP | T | M | EV-003 | Under Review | Need ICD from sim vendor |
| ASSUM-004 | Biometric sensor data (HRV, GSR) streamed at ≤ 10 Hz | T | M | EV-004 | Under Review | Depends on sensor contract |
| ASSUM-005 | Doctrine/SOP corpus available in machine-readable format (PDF → text extracted) | D | H | EV-005 | Validated | 2,000+ docs ingested in POC |
| ASSUM-006 | Instructor review latency < 15 min per coaching item (async) | B | M | EV-006 | Hypothesis | Based on current workflow study |
| ASSUM-007 | Trainee population ≤ 5,000 concurrent active users (MVP) | B | H | EV-007 | Validated | Scope defined by sponsor |
| ASSUM-008 | Classification handling: system runs on SIPRNet; no TS/SCI data in MVP | E | H | EV-008 | Validated | Security accreditation boundary |
| ASSUM-009 | Air-gapped deployment: no outbound internet at runtime | E | H | EV-009 | Validated | CI/CD builds online; runtime offline |
| ASSUM-010 | Model weights & prompts version-controlled in Git LFS | T | H | EV-010 | Validated | Part of M5 kernel registry |
| ASSUM-011 | Event Bus persistence (Kafka/Redis Streams) available on target infra | T | M | EV-011 | Under Review | Infra team evaluating options |
| ASSUM-012 | Vector DB (Qdrant/Weaviate) for RAG available on target infra | T | M | EV-012 | Under Review | Same as ASSUM-011 |
| ASSUM-013 | Human reviewers have role-based access (Instructor, Supervisor, Safety) | O | H | EV-013 | Validated | RBAC defined in Governance Harness |
| ASSUM-014 | Feedback loop: post-mission performance data available within 24h | D | M | EV-014 | Hypothesis | Depends on debrief system API |
| ASSUM-015 | Prompt templates are domain-specific and versioned per harness | T | H | EV-015 | Validated | Part of LLD (M4) |
| ASSUM-016 | No PII in simulator telemetry (only pseudonymized IDs) | D | H | EV-016 | Validated | Privacy review completed |
| ASSUM-017 | All external dependencies (LLM providers, model hubs) accessible during build only | E | H | EV-017 | Validated | Air-gap build pipeline designed |
| ASSUM-018 | Instructor editing of AI drafts does not introduce safety violations | B | M | EV-018 | Under Review | Governance harness re-validates |
| ASSUM-019 | System operates in English only (MVP); i18n deferred | B | H | EV-019 | Validated | Sponsor confirmed |
| ASSUM-020 | Training effectiveness measured via existing LMS metrics (pass rates, time-to-qual) | B | M | EV-020 | Hypothesis | Integration with LMS TBD |

---

## Assumption Validation Process

1. **Initial Registration** – All assumptions captured here at M1 freeze.
2. **Evidence Collection** – Each assumption linked to `docs/evidence.md` entries (test results, vendor docs, interviews, POC data).
3. **Confidence Review** – At each milestone gate, Assumption Store reviewed:
   - Confidence upgraded (L→M→H) as evidence accumulates
   - Confidence downgraded if contradicted
   - New assumptions added (Unknown Discovery Engine feeds)
4. **Freeze Boundary** – Post-M3, assumptions require ADR to change (same as invariants).
5. **Violation Handling** – If runtime data violates High-confidence assumption → Failure Intelligence Engine creates `FailureInsight`, triggers `AssumptionViolation`, may spawn new spike.

---

## High-Risk Assumptions (Confidence ≤ M, High Impact)

| ID | Risk if Wrong | Mitigation |
|----|---------------|------------|
| ASSUM-003 | Signal Monitoring harness cannot parse telemetry → no coaching signals | Spike M2: build parser adapter framework; fallback to CSV export |
| ASSUM-004 | Biometric data unavailable → stress/inattention detection degraded | Design graceful degradation: use simulator-only features |
| ASSUM-006 | Instructor bottleneck → coaching backlog, stale feedback | Async queue + priority triage; auto-approve low-risk drills (Governance) |
| ASSUM-011/012 | Infra missing → Kernel services cannot deploy | M3 decision: include infra-as-code (Terraform) in scope; fallback to embedded SQLite/FAISS |
| ASSUM-014 | No outcome data → Feedback/Learning harness blind | Synthetic feedback generator for dev; real integration spike M8 |

---

## Assumption Traceability
Each assumption referenced in:
- **Kernel**: Assumption Store reads this register at startup
- **Harness LLD**: Input contracts cite relevant ASSUM-XXX
- **Test Plans**: `tests/test_assumptions_*.py` validate critical assumptions
- **ADRs**: Any assumption change → ADR with before/after confidence