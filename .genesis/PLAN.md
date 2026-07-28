# PLAN.md

## Milestones for the CoachAirForceOne project (derived from Harness Engineering Operating System)

Each milestone includes a single outcome, an exact demo command, a freeze boundary, and assigned skills/artifacts.

---

### M1: Project Setup and Intent Capture
**Outcome:** Repository initialized with README, LICENSE, and core HEOS artifacts: INTENT.md, ASSUMPTIONS.md, EVIDENCE.md, INVARIANTS.md, plus Genesis spine files (KICKOFF.md, CURRENT.md, PLAN.md, LOOPS.md, context-graph.json).  
**Demo Command:** `ls -la .genesis/KICKOFF.md .genesis/CURRENT.md .genesis/PLAN.md .genesis/LOOPS.md .genesis/context-graph.json docs/04-harness-engineering/engineering-kernel.md docs/04-harness-engineering/harness-catalog.md docs/04-harness-engineering/LOOPS.md .genesis/context-graph.json docs/04-harness-engineering/engineering-kernel.md docs/04-harness-engineering/harness-catalog.md docs/04-harness-engineering/failure-intelligence.md docs/04-harness-engineering/regression-intelligence.md docs/04-harness-engineering/unknown-discovery.md docs/intent.md docs/assumptions.md docs/evidence.md docs/invariants.md README.md LICENSE`  
**Freeze Boundary:** No further changes to intent, assumptions, evidence, invariants, or the engineering kernel definition without going through change control (ADR).  
**Assigned Skills:** genesis, harness-engineering-skill

---

### M2: Define Requirements and Use Cases
**Outcome:** Functional and non‑functional requirements, use cases, user stories, system context diagram, and traceability matrix completed.  
**Demo Command:** `ls -la docs/requirements/ docs/context/ docs/traceability.xlsx docs/usage-case.md`  
**Freeze Boundary:** Requirements are locked; new requirements must be submitted as change requests.  
**Assigned Skills:** harness-engineering-skill

---

### M3: Architectural Design (High‑Level Design)
**Outcome:** High‑level design diagrams (System Context, HLD, ERA, Kernel, Knowledge Flow, Failure Intelligence, Unknown Discovery, Regression Intelligence, Organizational Memory, Harness Interaction) and architecture index completed.  
**Demo Command:** `ls -la docs/architecture/*.drawio docs/architecture/architecture.md`  
**Freeze Boundary:** HLD structure fixed; detailed LLD may still evolve.  
**Assigned Skills:** harness-engineering-skill

---

### M4: Low‑Level Design (LLD) for Each Harness
**Outcome:** LLD Mermaid diagrams and markdown specs for all eight core harnesses (Signal Monitoring, Prospect Identification, Research, Outreach Generation, Human Review, Conversation Management, Feedback/Learning, Governance).  
**Demo Command:** `ls -la docs/architecture/lld/`  
**Freeze Boundary:** LLD for each harness fixed; implementation must conform.  
**Assigned Skills:** harness-engineering-skill

---

### M5: Implement Engineering Kernel
**Outcome:** Kernel modules (intent store, assumption store, evidence log, reasoning engine, decision maker, knowledge updater, service registry) with unit tests all passing.  
**Demo Command:** `python -m pytest tests/test_kernel_*.py -v`  
**Freeze Boundary:** Kernel interfaces stable.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M6: Implement Signal Monitoring Harness
**Outcome:** Signal monitoring harness (fetcher, filter, scorer, publisher) with unit and integration tests passing.  
**Demo Command:** `python -m pytest tests/test_signal_monitor_*.py -v`  
**Freeze Boundary:** SignalEvent structure fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M7: Implement Prospect Identification Harness
**Outcome:** Prospect identification harness scoring signals to candidates, tests passing.  
**Demo Command:** `python -m pytest tests/test_prospect_identification_*.py -v`  
**Freeze Boundary:** ProspectCandidate structure fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M8: Implement Research Harness
**Outcome:** Research harness enriching candidates with internal/external data, tests passing.  
**Demo Command:** `python -m pytest tests/test_research_*.py -v`  
**Freeze Boundary:** ResearchPack structure fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M9: Implement Outreach Generation Harness
**Outcome:** Outreach generation harness creating personalized drafts via LLM, tests passing.  
**Demo Command:** `python -m pytest tests/test_outreach_generation_*.py -v`  
**Freeze Boundary:** Outreach draft format fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M10: Implement Human Review Harness
**Outcome:** Human review harness capturing approve/edit/reject decisions, tests passing.  
**Demo Command:** `python -m pytest tests/test_human_review_*.py -v`  
**Freeze Boundary:** ReviewDecision structure fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M11: Implement Conversation Management Harness
**Outcome:** Conversation management harness tracking threads and replies, tests passing.  
**Demo Command:** `python -m pytest tests/test_conversation_management_*.py -v`  
**Freeze Boundary:** ConversationThread structure fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M12: Implement Feedback/Learning Harness
**Outcome:** Feedback/learning harness updating models/prompts based on outcomes, tests passing.  
**Demo Command:** `python -m pytest tests/test_feedback_learning_*.py -v`  
**Freeze Boundary:** Update mechanisms fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M13: Implement Governance Harness
**Outcome:** Governance harness enforcing policies (PII, approval, rate limits), tests passing.  
**Demo Command:** `python -m pytest tests/test_governance_*.py -v`  
**Freeze Boundary:** Policy interface fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M14: Wire Harnesses to Kernel and Event Bus
**Outcome:** All harnesses lookup kernel services via Registry and communicate via internal event bus; end‑to‑end flow tested.  
**Demo Command:** `python -m pytest tests/test_integration_*.py -v`  
**Freeze Boundary:** Interaction contracts fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M15: Create API Facade (Optional)
**Outcome:** Simple HTTP endpoint (FastAPI) to trigger polls and view status, with OpenAPI spec.  
**Demo Command:** `curl -s http://localhost:8000/status | jq .`  
**Freeze Boundary:** API contract fixed.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M16: Write Verification and Acceptance Tests
**Outcome:** Acceptance test suite validating the system against the problem statement criteria, all passing.  
**Demo Command:** `python -m pytest tests/test_acceptance_*.py -v`  
**Freeze Boundary:** Acceptance criteria locked.  
**Assigned Skills:** harness-engineering-skill, test-driven-development

---

### M17: Capture Knowledge and Produce Artifacts
**Outcome:** ADRs written, knowledge.log populated, traceability matrix updated, organizational memory artifacts (LEARNED.md, PROCESS_IMPROVEMENTS.md) created.  
**Demo Command:** `ls -la docs/adr/ knowledge.log docs/learned.md docs/process_improvements.md`  
**Freeze Boundary:** Knowledge artifacts immutable after recording.  
**Assigned Skills:** harness-engineering-skill

---

### M18: Final Review and Exit Criteria
**Outcome:** All Harness Engineering exit criteria satisfied; ready for deployment/demo.  
**Demo Command:** `echo "All checks passed – see DONE.html, PLAN.md, and test results."`  
**Freeze Boundary:** Project complete.  
**Assigned Skills:** harness-engineering-skill

--- 

## Verification Gates & Exit Criteria (per Milestone)

| Milestone | Verification Gate | Exit Criteria |
|-----------|-------------------|---------------|
| M1 | Artifact existence & lint check | All listed files present, non‑empty, and committed |
| M2 | Requirements review sign‑off | Requirements baseline approved, traceability matrix complete |
| M3 | Architecture review | HLD diagrams reviewed, no unimplemented components, ADR for key decisions |
| M4 | LLD review | LLD specs conform to HLD, interface contracts defined |
| M5 | Kernel unit tests | All kernel tests pass (≥90% line coverage) |
| M6‑M13 | Harness unit+integration tests | Each harness test suite passes, interfaces match kernel |
| M14 | Integration test suite | End‑to‑end scenarios pass, event bus verified |
| M15 | API contract validation | OpenAPI spec matches implementation, health‑check passes |
| M16 | Acceptance test suite | All acceptance criteria met, performance benchmarks met |
| M17 | Knowledge capture review | ADRs created, LEARNED.md updated, PROCESS_IMPROVEMENTS.md updated |
| M18 | Final readiness review | All prior gates passed, documentation complete, release tag ready |

**Reliability Check (applies to every milestone):** After completing the verification gate for a milestone, run an automated reliability check that confirms any reported changes are actually present in the repository (e.g., via `git diff`, file existence, or test output). No milestone is considered complete without passing this check.

--- 

## Required Evidence (per Milestone)

- **M1:** Signed intent statement, assumptions list, evidence log, invariants list.
- **M2:** Requirements document, use‑case specifications, user stories, traceability matrix.
- **M3:** Architecture diagrams (drawio), architecture index, ADRs for major decisions.
- **M4:** LLD diagrams, interface definition files (IDL or OpenAPI snippets).
- **M5:** Kernel source code, unit test reports, coverage report.
- **M6‑M13:** Harness source code, unit/integration test reports, mock service logs.
- **M14:** Integration test reports, event bus message logs, latency measurements.
- **M15:** API server code, OpenAPI spec, curl/Postman test results.
- **M16:** Acceptance test report, performance test results, security scan report.
- **M17:** ADR files, knowledge.log entries, learned.md updates, process improvements.
- **M18:** Release notes, deployment checklist, final sign‑off meeting minutes.

---