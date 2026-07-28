# Invariants Document

## Purpose
Invariants are **non-negotiable constraints** that must hold at all times across all harnesses, the Kernel, and the deployed system. Violations are treated as critical failures, trigger immediate Failure Intelligence Engine analysis, and block deployment until resolved.

---

## Invariant Catalog

| ID | Invariant | Description | Enforcement Layer | Violation Response |
|----|-----------|-------------|-------------------|-------------------|
| INV-001 | **Customer Trust** | No unauthorized data exposure, no coercive coaching, no manipulation of trainee records. All outputs auditable. | Governance Harness (policy engine), Kernel (audit log) | Immediate quarantine of offending harness; FIE root-cause; ADR required |
| INV-002 | **Data Privacy & Classification** | All PII/PHI encrypted at rest (AES-256-GCM) and in transit (TLS 1.3 / FIPS). Classification labels (UNCLASS–TS//SCI) enforced on every artifact; no cross-label data flow without explicit downgrader. | Kernel (storage abstraction), Governance Harness (label checks), Infrastructure (STIG) | Block write; alert Security; FIE investigation |
| INV-003 | **Human-in-the-Loop Mandatory** | No coaching output (feedback, drill, recommendation) reaches a trainee without a `ReviewDecision.action == APPROVE` from authorized instructor. | Human Review Harness (enforced), Kernel (event bus schema requires decision) | Pipeline halts; FIE captures bypass attempt |
| INV-004 | **Explainability** | Every AI-generated artifact (OutreachDraft, ResearchPack summary, ProspectCandidate score) includes: `rationale` (natural language), `evidence_refs` (list of EvidenceLog IDs), `confidence` (0.0–1.0). | Kernel (schema validation), all harnesses (output contract) | Reject artifact; harness must retry with explanation |
| INV-005 | **Traceability** | Every requirement → design → code → test → evidence → decision chain is complete and queryable via context-graph. No orphan artifacts. | Kernel (traceability API), CI gate (check_traceability.py) | CI fails; milestone blocked |
| INV-006 | **Modular Architecture** | Harnesses communicate **only** via Kernel Event Bus with versioned schemas. No direct imports, shared DB, or RPC between harnesses. Kernel interfaces are the sole integration point. | Architecture review (ADR), CI schema compatibility test, Service Registry | ADR required for any exception; CI enforces schema registry |
| INV-007 | **Knowledge Capture** | Each engineering loop (milestone, sprint, incident) produces ≥1 knowledge artifact: ADR, updated assumption, evidence entry, or process improvement. | Kernel (Knowledge Updater), CI gate (check_knowledge_capture.py) | Milestone not closable; retro generates artifact |
| INV-008 | **Failure Learning** | Every failure (error, SLA breach, invariant violation, regression) produces a FailureInsight logged to Failure Intelligence Engine, with root cause, violated assumption (if any), and improvement action. | Failure Intelligence Engine (auto), Governance Harness (policy) | FIE alert; deployment blocked until insight recorded |
| INV-009 | **Regression Prevention** | No previously fixed failure signature re-appears without Regression Intelligence Engine detection and automated remediation trigger. | Regression Intelligence Engine (baseline monitoring) | RIE alert; auto-rollback if configured; FIE analysis |
| INV-010 | **Unknown Discovery** | System continuously scans for Unknown Unknowns (anomalies, assumption gaps, uncovered scenarios) and converts them to Known Unknowns with investigation tickets within 24h. | Unknown Discovery Engine (continuous) | UDE dashboard shows >0 untriaged items → block release |
| INV-011 | **Model Agnosticism** | No harness contains provider-specific logic (OpenAI, Anthropic, local). All LLM calls via Kernel LLM Adapter interface (prompt → response). Swapping provider requires config change only. | Kernel (LLM Adapter), CI (grep for provider imports) | CI fails on direct provider SDK usage |
| INV-012 | **Air-Gap Operability** | Zero external network calls at runtime. All models, data, deps pre-bundled. Build-time fetching only in controlled mirror. | Build pipeline (no-egress policy), Runtime (network namespace) | Deployment fails; CI enforces |
| INV-013 | **Security by Default** | All inter-service communication mutually authenticated (mTLS). Secrets managed via Vault/SealedSecrets; no plaintext in config, code, or logs. | Kernel (service mesh config), CI (secret scan) | CI fails; deployment blocked |
| INV-014 | **Immutable Audit Trail** | All Kernel stores (Intent, Assumptions, Evidence, Decisions, Knowledge) are append-only with cryptographic hash chaining. Tampering detectable. | Kernel (storage layer), FIE (integrity check) | FIE alert; forensic investigation |
| INV-015 | **Graceful Degradation** | If any single harness fails, Kernel isolates it (circuit breaker) and continues operating remaining harnesses. No cascade failures. | Kernel (circuit breaker, health checks), Harness (self-health endpoint) | Degraded mode alert; FIE analyzes root cause |

---

## Invariant Verification Gates

| Gate | When | What | Tool |
|------|------|------|------|
| **Static Analysis** | Every commit | No direct provider imports; no hardcoded secrets; schema version references valid | `scripts/check_invariants_static.py` |
| **Contract Test** | PR merge | All harness input/output schemas match Kernel registry; version compatibility | `pytest tests/contract/` |
| **Invariant Smoke Test** | Pre-deploy | All 15 invariants exercised in integration environment; no violations | `pytest tests/invariant_smoke/` |
| **Runtime Monitor** | Continuous | Governance Harness streams invariant health to Prometheus; alerts on any breach | `prometheus/rules/invariants.yml` |
| **Periodic Audit** | Per milestone | Manual review of invariant coverage, new risks, false positive/negative rates | Milestone retrospective |

---

## Invariant Evolution Process

1. **Propose Change** – Any team member files ADR proposing invariant modification (add/remove/relax/tighten).
2. **Impact Analysis** – Kernel team + affected harness owners analyze: blast radius, test coverage, migration path.
3. **Stakeholder Review** – Safety, Security, Training Command reps sign off.
4. **CCB Decision** – Change Control Board votes (requires 2/3 majority).
5. **Implementation** – ADR merged; code changes deployed behind feature flag; invariant monitors updated.
6. **Verification** – 30-day shadow mode with enhanced monitoring; then full enforcement.

**Note:** INV-001, INV-002, INV-003, INV-004 are **foundational** and cannot be relaxed without Sponsor written authorization.

---

## Invariant Traceability Matrix (Excerpt)

| Invariant | Requirements | Design Artifacts | Code Locations | Tests |
|-----------|--------------|------------------|----------------|-------|
| INV-001 | REQ-SEC-001, REQ-GOV-001 | ADR-003 (Trust Model), Governance LLD | `harnesses/governance/policy_engine.py` | `tests/test_invariant_trust.py` |
| INV-002 | REQ-SEC-002, REQ-SEC-003 | ADR-005 (Classification), Kernel Storage LLD | `kernel/storage/encrypted_store.py` | `tests/test_invariant_crypto.py` |
| INV-003 | REQ-GOV-002, REQ-AI-001 | ADR-001 (Human-in-Loop), Human Review LLD | `harnesses/human_review/decision_gate.py` | `tests/test_invariant_hitl.py` |
| INV-004 | REQ-AI-002, REQ-AI-003 | ADR-002 (Explainability), Kernel Schema Registry | `kernel/schemas/output_contract.py` | `tests/test_invariant_explain.py` |
| INV-005 | REQ-ENG-001 | ADR-004 (Traceability), Context Graph Spec | `kernel/traceability/graph.py` | `tests/test_invariant_trace.py` |
| INV-006 | REQ-ARCH-001 | ADR-006 (Modularity), Event Bus Schema | `kernel/event_bus/registry.py` | `tests/test_invariant_modular.py` |
| INV-007 | REQ-ENG-002 | ADR-007 (Knowledge Capture), Knowledge Updater | `kernel/knowledge/updater.py` | `tests/test_invariant_knowledge.py` |
| INV-008 | REQ-ENG-003 | ADR-008 (Failure Intelligence), FIE Spec | `kernel/failure_intelligence/engine.py` | `tests/test_invariant_failure.py` |
| INV-009 | REQ-ENG-004 | ADR-009 (Regression Intelligence), RIE Spec | `kernel/regression_intelligence/engine.py` | `tests/test_invariant_regression.py` |
| INV-010 | REQ-ENG-005 | ADR-010 (Unknown Discovery), UDE Spec | `kernel/unknown_discovery/engine.py` | `tests/test_invariant_unknown.py` |
| INV-011 | REQ-ARCH-002 | ADR-011 (Model Agnosticism), LLM Adapter Spec | `kernel/llm/adapter.py` | `tests/test_invariant_model_agnostic.py` |
| INV-012 | REQ-OPS-001 | ADR-012 (Air-Gap), Offline Build Spec | `ci/offline_build_pipeline.yaml` | `tests/test_invariant_airgap.py` |
| INV-013 | REQ-SEC-004 | ADR-013 (Zero Trust), Service Mesh Config | `infra/istio/mtls_policy.yaml` | `tests/test_invariant_mtls.py` |
| INV-014 | REQ-ENG-006 | ADR-014 (Immutable Audit), Kernel Storage | `kernel/storage/append_only.py` | `tests/test_invariant_audit.py` |
| INV-015 | REQ-OPS-002 | ADR-015 (Resilience), Circuit Breaker Spec | `kernel/resilience/circuit_breaker.py` | `tests/test_invariant_graceful.py` |

---

## Invariant Health Dashboard (Prometheus Metrics)

| Metric | Type | Description | Alert Threshold |
|--------|------|-------------|-----------------|
| `invariant_violations_total` | Counter | Total violations by invariant_id | > 0 → critical |
| `invariant_check_duration_seconds` | Histogram | Latency of invariant checks | p99 > 5s → warning |
| `invariant_coverage_ratio` | Gauge | % of code paths covered by invariant tests | < 0.95 → warning |
| `fie_insights_generated_total` | Counter | Failure insights generated | N/A (trend) |
| `rie_regressions_detected_total` | Counter | Regressions caught by RIE | > 0 → warning |
| `ude_untriaged_unknowns` | Gauge | Unknown discovery items untriaged > 24h | > 0 → critical |

---

*End of Invariants Document*