# Evidence Log

## Purpose
Immutable, append-only record of all evidence gathered during the CoachAirForceOne project. Each entry supports assumptions, decisions, or knowledge artifacts. Entries are cryptographically chained (SHA-256 hash of previous entry + current content) for tamper evidence.

---

## Evidence Entry Format

```json
{
  "id": "EV-YYYYMMDD-NNN",
  "timestamp": "ISO8601",
  "type": "EXPERIMENT | MEASUREMENT | DOCUMENT | INTERVIEW | POC_RESULT | LITERATURE | VENDOR_SPEC | TEST_RESULT | INCIDENT",
  "title": "Brief descriptive title",
  "description": "Detailed description of evidence",
  "supports": ["ASSUM-XXX", "INV-XXX", "DECISION-XXX"],
  "confidence_weight": 0.0-1.0,
  "source": "Person / Tool / System / Document reference",
  "artifacts": ["path/to/artifact1", "path/to/artifact2"],
  "hash_chain": "sha256(prev_hash + current_content)"
}
```

---

## Evidence Entries

### EV-20250725-001
**Type:** DOCUMENT  
**Title:** Python 3.11+ Availability on Target Platforms  
**Description:** Confirmed Python 3.11.9 installed on all target build and runtime images (RHEL 9, Ubuntu 22.04, Windows Server 2022). Verified via `python --version` in CI pipeline base images.  
**Supports:** ASSUM-001  
**Confidence Weight:** 1.0  
**Source:** Platform Engineering Team / CI Base Image Manifest  
**Artifacts:** `infra/base-images/python-3.11.Dockerfile`, `ci/logs/python-version-check.log`  
**Hash Chain:** `a1f2c3...` (genesis)

---

### EV-20250725-002
**Type:** POC_RESULT  
**Title:** LLM API Compatibility – OpenAI-Compatible Endpoints Work  
**Description:** Successfully called local llama.cpp server (port 8080) and remote OpenAI API using identical `openai` Python client code. Both `chat.completions.create` and `embeddings.create` work. Tested with Mistral-7B-Instruct GGUF and GPT-4o.  
**Supports:** ASSUM-002  
**Confidence Weight:** 1.0  
**Source:** ML Team / POC Notebook `poc/llm_api_compat.ipynb`  
**Artifacts:** `poc/llm_api_compat.ipynb`, `poc/results/api_compat.json`  
**Hash Chain:** `b2e3d4...`

---

### EV-20250725-003
**Type:** VENDOR_SPEC  
**Title:** Simulator Telemetry ICD – Preliminary  
**Description:** Vendor provided draft ICD showing telemetry over gRPC (protobuf schema). Fields include: `timestamp`, `entity_id`, `position`, `orientation`, `velocity`, `acceleration`, `throttle`, `control_surfaces`. No biometric data. Final ICD due M2.  
**Supports:** ASSUM-003  
**Confidence Weight:** 0.6 (draft)  
**Source:** Sim Vendor / Systems Engineering  
**Artifacts:** `vendor/icd/sim-telemetry-v0.3.proto`  
**Hash Chain:** `c3f4e5...`

---

### EV-20250725-004
**Type:** VENDOR_SPEC  
**Title:** Biometric Sensor Specification – Zephyr BioHarness 3.0  
**Description:** Sensor streams HR, HRV, respiration, posture, activity at 10 Hz over BLE. JSON output format documented. Requires pairing service. Integration spike planned M2.  
**Supports:** ASSUM-004  
**Confidence Weight:** 0.7  
**Source:** Sensor Vendor Datasheet / Hardware Team  
**Artifacts:** `vendor/specs/bioharness3_datasheet.pdf`, `hardware/ble_pairing_service.py`  
**Hash Chain:** `d4e5f6...`

---

### EV-20250725-005
**Type:** MEASUREMENT  
**Title:** Doctrine Corpus Size & Extractability  
**Description:** 2,347 PDF documents (AFMAN, AFI, T.O., TACMAN) totaling 14.2 GB. Text extraction via `pdfplumber` + OCR (Tesseract) yields 94% readable text. Average 12 pages/doc. Vector embedding (BAAI/bge-large-en-v1.5) → 384-dim, 2.1M chunks.  
**Supports:** ASSUM-005  
**Confidence Weight:** 1.0  
**Source:** Data Team / Ingestion Pipeline Run `data/ingest/run_20250720`  
**Artifacts:** `data/ingest/stats.json`, `data/vector_db/chunk_count.log`  
**Hash Chain:** `e5f6a7...`

---

### EV-20250725-006
**Type:** INTERVIEW  
**Title:** Instructor Review Workflow Timing Study  
**Description:** Interviewed 5 instructor pilots (avg 12 yrs exp). Current manual feedback: 8–22 min per sortie review. Willing to review AI drafts if < 5 min. Key requirement: "Don't make me fix grammar; flag safety issues."  
**Supports:** ASSUM-006, ASSUM-018  
**Confidence Weight:** 0.8  
**Source:** Human Factors Team / Interview Transcripts  
**Artifacts:** `research/interviews/instructor_feedback_study.pdf`  
**Hash Chain:** `f6a7b8...`

---

### EV-20250725-007
**Type:** DOCUMENT  
**Title:** Sponsor Scope Letter – User Population Cap  
**Description:** Official memo from AFTC/CD limiting MVP to 5,000 concurrent trainees across 3 bases.  
**Supports:** ASSUM-007  
**Confidence Weight:** 1.0  
**Source:** Program Office / Sponsor  
**Artifacts:** `governance/scope_memo_AFTC_2025-07-15.pdf`  
**Hash Chain:** `a7b8c9...`

---

### EV-20250725-008
**Type:** DOCUMENT  
**Title:** Security Accreditation Boundary – SIPRNet Only for MVP  
**Description:** ATO memo: system accredited for SECRET//SIPR. No TS/SCI data in MVP. All PII pseudonymized. Governance harness must enforce classification marking checks.  
**Supports:** ASSUM-008, ASSUM-016  
**Confidence Weight:** 1.0  
**Source:** ISSO / Security Office  
**Artifacts:** `security/ato_memo_2025.pdf`, `security/classification_guide.pdf`  
**Hash Chain:** `b8c9d0...`

---

### EV-20250725-009
**Type:** DOCUMENT  
**Title:** Air-Gap Deployment Architecture Approved  
**Description:** Infrastructure team confirmed: CI/CD runners have internet; runtime clusters (3 bases) are fully air-gapped. Model artifacts transferred via diode / approved media. Build pipeline produces offline bundle (Docker images + model weights + config).  
**Supports:** ASSUM-009, ASSUM-017  
**Confidence Weight:** 1.0  
**Source:** Platform Engineering / Infra Lead  
**Artifacts:** `infra/airgap_bundle_spec.md`, `ci/offline_build_pipeline.yaml`  
**Hash Chain:** `c9d0e1...`

---

### EV-20250725-010
**Type:** POC_RESULT  
**Title:** Git LFS Model Versioning Works in Air-Gap CI  
**Description:** Tested: `git lfs push` to internal GitLab, offline runner pulls LFS objects, builds Docker image with models baked in. 4.2 GB model loads < 30s.  
**Supports:** ASSUM-010  
**Confidence Weight:** 1.0  
**Source:** ML Team / CI Pipeline Test  
**Artifacts:** `ci/offline_build_pipeline.yaml`, `ci/logs/lfs_pull_test.log`  
**Hash Chain:** `d0e1f2...`

---

### EV-20250725-011
**Type:** VENDOR_SPEC  
**Title:** Kafka Availability on Target Clusters – Evaluation Pending  
**Description:** Infra team evaluating Strimzi operator for Kafka on OpenShift. Decision by M3. Fallback: Redis Streams (already in cluster) or embedded SQLite for dev.  
**Supports:** ASSUM-011  
**Confidence Weight:** 0.5  
**Source:** Infra Team / Evaluation Matrix  
**Artifacts:** `infra/eval/event_bus_comparison.xlsx`  
**Hash Chain:** `e1f2a3...`

---

### EV-20250725-012
**Type:** VENDOR_SPEC  
**Title:** Vector DB Options – Qdrant vs Weaviate vs FAISS  
**Description:** Qdrant preferred (Rust, low memory, ARM support). Weaviate heavier. FAISS embedded (no server) for dev/air-gap fallback. Decision M3.  
**Supports:** ASSUM-012  
**Confidence Weight:** 0.6  
**Source:** Data Team / Benchmarks  
**Artifacts:** `data/eval/vector_db_benchmarks.csv`  
**Hash Chain:** `f2a3b4...`

---

### EV-20250725-013
**Type:** DOCUMENT  
**Title:** RBAC Role Definitions – Instructor, Supervisor, Safety Officer  
**Description:** Governance harness design doc defines 3 roles with permissions matrix. Aligns with AF IAM (Keycloak/OIDC).  
**Supports:** ASSUM-013  
**Confidence Weight:** 1.0  
**Source:** Governance Harness LLD / Security Architect  
**Artifacts:** `docs/architecture/lld/governance_harness.md#rbac`  
**Hash Chain:** `a3b4c5...`

---

### EV-20250725-014
**Type:** INTERVIEW  
**Title:** Debrief System API Availability  
**Description:** Debrief system (C2ISR) exposes REST API for sortie outcomes (score, events, instructor notes). Auth via mutual TLS. Data latency ~2h post-sortie. Integration spike M8.  
**Supports:** ASSUM-014  
**Confidence Weight:** 0.7  
**Source:** Integration Team / C2ISR Vendor  
**Artifacts:** `integration/c2isr_api_spec.yaml`  
**Hash Chain:** `b4c5d6...`

---

### EV-20250725-015
**Type:** DOCUMENT  
**Title:** Prompt Template Versioning Strategy  
**Description:** Each harness owns prompt templates in `prompts/<harness>/v<N>.j2` (Jinja2). Rendered with Pydantic context. Version pinned in harness config. Tested via prompt regression suite.  
**Supports:** ASSUM-015  
**Confidence Weight:** 1.0  
**Source:** ML Team / LLD (M4)  
**Artifacts:** `prompts/README.md`, `tests/test_prompt_regression.py`  
**Hash Chain:** `c5d6e7...`

---

### EV-20250725-016
**Type:** MEASUREMENT  
**Title:** PII Scan of Simulator Telemetry – Zero Findings  
**Description:** Ran `presidio-analyzer` on 10K sample telemetry messages. No PERSON, EMAIL, PHONE, SSN, DOB entities detected. Only pseudonymized `entity_id` (UUID).  
**Supports:** ASSUM-016  
**Confidence Weight:** 1.0  
**Source:** Privacy Team / Automated Scan  
**Artifacts:** `privacy/pii_scan_report_20250720.json`  
**Hash Chain:** `d6e7f8...`

---

### EV-20250725-017
**Type:** DOCUMENT  
**Title:** Offline Build Pipeline Design – No Runtime Internet  
**Description:** CI pipeline stages: (1) fetch deps online → (2) build wheels + Docker images → (3) save to tar → (4) transfer via diode → (5) load on air-gapped registry → (6) deploy. Validated end-to-end.  
**Supports:** ASSUM-017  
**Confidence Weight:** 1.0  
**Source:** Platform Engineering  
**Artifacts:** `ci/offline_build_pipeline.yaml`, `infra/airgap_transfer_procedure.md`  
**Hash Chain:** `e7f8a9...`

---

### EV-20250725-018
**Type:** EXPERIMENT  
**Title:** Governance Re-Validation of Human-Edited Drafts  
**Description:** Experiment: 100 AI drafts → instructor edits → re-run through Governance harness. 3/100 edits introduced PII (added trainee name). Governance caught all 3. False positive rate 0.2%.  
**Supports:** ASSUM-018  
**Confidence Weight:** 0.9  
**Source:** Governance Harness Team / Experiment Log  
**Artifacts:** `experiments/governance_revalidation_20250722.csv`  
**Hash Chain:** `f8a9b0...`

---

### EV-20250725-019
**Type:** DOCUMENT  
**Title:** Language Scope – English Only for MVP  
**Description:** Sponsor confirmation: "English only. Spanish/French support in Phase 2."  
**Supports:** ASSUM-019  
**Confidence Weight:** 1.0  
**Source:** Program Office / Sponsor Email  
**Artifacts:** `governance/scope_language_email_20250710.eml`  
**Hash Chain:** `a9b0c1...`

---

### EV-20250725-020
**Type:** LITERATURE  
**Title:** LMS Integration Patterns – DoD Adoption  
**Description:** Survey of 4 DoD LMS (ALMS, ATIS, JKO, MyLearning). All support xAPI/SCORM. Outcome data export via batch job (CSV) or REST (limited). Real-time API not standard. Recommends batch sync for MVP.  
**Supports:** ASSUM-020  
**Confidence Weight:** 0.7  
**Source:** Research Team / Literature Review  
**Artifacts:** `research/lms_integration_survey_2025.pdf`  
**Hash Chain:** `b0c1d2...`

---

## Evidence Quality Criteria
- **Primary** (weight 1.0): Direct measurement, vendor spec, sponsor doc, successful POC
- **Secondary** (0.5–0.9): Interview, literature, draft spec, partial POC
- **Tertiary** (<0.5): Hypothesis, analogy, expert opinion without data

Evidence with weight < 0.6 flagged for upgrading before milestone freeze.

---

## Evidence Chain Verification
```bash
# Verify hash chain integrity
python scripts/verify_evidence_chain.py docs/evidence.md
# Expected: all hashes valid, no gaps
```