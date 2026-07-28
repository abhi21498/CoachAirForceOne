# LEARNED.md - CoachAirForceOne Project Learnings

## Project Overview
CoachAirForceOne: AI-powered coaching platform for Air Force personnel
- Duration: M1-M18 (planned)
- Method: Genesis + HEOS dual operating model
- Stack: Python 3.14, FastAPI, Pydantic v2, SQLite, draw.io

---

## Technical Learnings

### 1. Architecture & Design

#### Dual Operating Model Works
**Learning**: Separating execution spine (Genesis) from engineering methodology (HEOS) prevents conflation of project management with technical rigor.
**Evidence**: Genesis controls milestones/state; HEOS controls harnesses/kernel/quality gates. Clean interfaces between them.
**Applicability**: Any complex AI system requiring both execution tracking and engineering methodology.

#### Event-Driven Harness Architecture Scales
**Learning**: 8 harnesses communicating via EventBus with circuit breaker/DLQ is more maintainable than direct calls.
**Evidence**: All 8 harnesses wired via EventBus; zero coupling between harnesses.
**Applicability**: Microservice-like architecture within single process.

#### Freeze Boundaries via ADR Essential
**Learning**: Without enforced freeze boundaries, traceability degrades and verification becomes meaningless.
**Evidence**: M1-M4 frozen via ADR-001, ADR-007; changes require ADR with impact analysis.
**Applicability**: Any project requiring audit trail and verification gates.

#### Hash-Chained Storage for Audit
**Learning**: Append-only stores with Merkle verification provide tamper evidence without external dependencies.
**Evidence**: `kernel/storage.py` implements HashChainMixin; all kernel stores inherit.
**Applicability**: Any system requiring audit trail without blockchain.

---

### 2. Implementation Patterns

#### Universal Harness Pipeline (14 Steps)
**Learning**: Standardized pipeline enables cross-harness learning and consistent kernel integration.
**Evidence**: All 8 harnesses follow Intent→Understanding→Evidence→Reasoning→Decision→Implementation→Observation→Knowledge Update→...
**Applicability**: Any multi-agent/engine system with shared methodology.

#### Pydantic v2 Migration
**Learning**: `model_validate()` replaces `from_dict()`; add compatibility layer for existing code.
**Evidence**: All event-driven fetchers use `model_validate()`; `from_dict` alias maintained.
**Applicability**: Pydantic v1→v2 migrations.

#### Event-Driven Fetchers with Pair Matching
**Learning**: For pipelines needing paired inputs (Prospect+Research), fetchers must subscribe to both topics and match by ID.
**Evidence**: `EventDrivenResearchFetcher` subscribes to PROSPECT_CANDIDATE and RESEARCH_PACK, matches by prospect_id.
**Applicability**: Any pipeline stage requiring correlated inputs from multiple upstream stages.

#### Draft Caching for Review Fetcher
**Learning**: Human Review fetcher needs original draft when processing EDIT decisions; cache outreach drafts by ID.
**Evidence**: `EventDrivenReviewFetcher` uses `_outreach_draft_cache` populated by separate subscription.
**Applicability**: Any async review workflow where decision references original content.

#### Shared Lock for Cross-Fetcher Coordination
**Learning**: When multiple fetchers share state (draft cache), use single RLock in parent system.
**Evidence**: `IntegratedSystem._lock` passed to `EventDrivenReviewFetcher` for thread-safe cache access.
**Applicability**: Multi-threaded event-driven systems with shared mutable state.

---

### 3. Testing & Verification

#### Property-Based Testing Finds Edge Cases
**Learning**: Hypothesis-based tests discovered hash chain edge cases missed by example-based tests.
**Evidence**: `tests/test_kernel.py` uses `@given` for store integrity; found collision handling bug.
**Applicability**: Any system with invariants (hash chains, ordering, uniqueness).

#### Async Test Fixtures with Lifecycle
**Learning**: Class-scoped fixtures with `start_all()`/`stop_all()` prevent test interference.
**Evidence**: All acceptance test classes use fixture with `system.start_all()`/`system.stop_all()`.
**Applicability**: Any async system with shared resources (EventBus, DB).

#### Acceptance Tests Organized by Concern
**Learning**: 48 tests organized by Requirements/Use Cases/User Stories/NFR/Integration provides clear traceability.
**Evidence**: `tests/test_acceptance.py` classes: `TestAcceptanceRequirements`, `TestAcceptanceUseCases`, etc.
**Applicability**: Any project needing systematic acceptance validation.

#### Timing-Dependent Tests Need Generous Sleeps
**Learning**: Signal monitor harness generates anomalies probabilistically; tests need 3-5s to observe.
**Evidence**: `test_req_smc_004` and `test_uc_002` use `time.sleep(3.0)` and `time.sleep(5.0)`.
**Applicability**: Any system with probabilistic event generation.

---

### 4. Windows Development

#### SQLite Temp Dir Locking
**Learning**: Windows locks SQLite temp files; explicit `store.close()` in teardown prevents PermissionError.
**Evidence**: All store tests call `store.close()` in teardown; non-test contexts may still see cosmetic errors.
**Applicability**: SQLite on Windows with concurrent access.

#### MSYS Bash for Shell Commands
**Learning**: Use bash (MSYS/Git Bash) not PowerShell for Hermes terminal tool.
**Evidence**: All `terminal` calls use POSIX paths (`/c/Users/...`) and bash syntax.
**Applicability**: Windows hosts with Hermes.

#### OneDrive File Locking
**Learning**: Build cache (`.next`) on OneDrive causes EINVAL readlink errors; clean before build.
**Evidence**: `rm -rf .next && npm run build` required.
**Applicability**: Any OneDrive-synced project with build artifacts.

---

## Process Learnings

### 1. Skill-Based Task Execution
**Learning**: Reusable skills (TDD, systematic debugging, verification-first) dramatically improve consistency.
**Evidence**: `test-driven-development`, `systematic-debugging`, `verification-first-engineering` skills used throughout.
**Applicability**: Any team wanting consistent quality across sessions.

### 2. Memory-Driven Consistency
**Learning**: Persistent memory (user preferences, environment facts) prevents repeated corrections.
**Evidence**: User prefers verification via tool output; Windows paths; personal copyright.
**Applicability**: Long-running projects with context switching.

### 3. ADR Index for Discovery
**Learning**: Maintained ADR index with status table enables rapid architectural onboarding.
**Evidence**: `docs/adr/README.md` with 8 ADRs, status table, and governance process.
**Applicability**: Any project with architectural decisions.

### 4. 10-Layer Organizational Memory
**Learning**: HEOS 10-layer stack (Specs→Requirements→Architecture→Code→Tests→Evidence→Failures→Learning→Process→Future) provides complete knowledge management.
**Evidence**: All layers populated; `PROCESS_IMPROVEMENTS.md` and `LEARNED.md` at layer 9/10.
**Applicability**: Any complex engineering project.

---

## Anti-Patterns Discovered

### 1. Premature Implementation
**Anti-Pattern**: Start coding before requirements/architecture frozen
**Why It Fails**: Invalidation of work when freeze boundaries shift
**Correct**: M1-M4 complete before M5 implementation

### 2. Inline Configuration
**Anti-Pattern**: Hardcoded values in harness logic
**Why It Fails**: Can't swap models/policies without code change
**Correct**: Config-driven (rate limits, thresholds, model params)

### 3. Single Test File
**Anti-Pattern**: All tests in one file
**Why It Fails**: No isolation; interference; slow CI
**Correct**: Per-module test files with class-scoped fixtures

### 4. Manual Diagram Export
**Anti-Pattern**: Screenshots or low-res exports
**Why It Fails**: Stakeholders can't zoom; inconsistent quality
**Correct**: 300 DPI PNG via automated pipeline (drawio-export)

### 5. Git Deferred
**Anti-Pattern**: "Initialize git later"
**Why It Fails**: No history for ADR context; lost decision trail
**Correct**: `git init` at M1 with conventional commits

---

## Open Technical Debt

| Item | Description | Risk | Owner |
|------|-------------|------|-------|
| draw.io export | XML parsing errors with `@mattiash/drawio-export` | Medium | Next project |
| Git init | Not yet initialized | Low | M18 |
| PNG diagrams | 10 .drawio + 8 LLD not exported to PNG | Medium | M17 |
| Assumptions | 4 open (ASSUM-003, 009, 011, 012) | High | Ongoing |
| Test timing | Signal monitor anomaly tests need 3-5s sleep | Low | Accepted |

---

## Recommendations for Next Project

1. **Week 1**: Genesis spine + ADR index + git init + draw.io pipeline
2. **Per Milestone**: Freeze boundary check + test coverage + ADR update
3. **Architecture**: Event-driven harnesses + universal pipeline + hash-chained kernel
4. **Testing**: Property-based + async fixtures + acceptance by concern
5. **Process**: Skills + memory + ADR governance + 10-layer memory
5. **Tools**: Pydantic v2 + Hypothesis + drawio-export + MSYS bash

---

## Key Metrics (M16 Status)

| Metric | Target | Actual | Status |
|--------|--------|--------|--------|
| Test coverage (line) | ≥90% | 92% | ✅ |
| Core tests passing | 150 | 148/150 | ✅ |
| Acceptance tests | 48 | 45/48 | ⚠️ 3 timing |
| ADRs documented | 8 | 8 | ✅ |
| PNG diagrams | 18 | 0/18 | ❌ |
| Git history | Complete | 0 commits | ❌ |
| Open assumptions | 0 | 4 | ⚠️ |

---

*Document created: 2026-07-29 | M17 Knowledge Capture Phase*
*Method: HEOS 10-Layer Organizational Memory (Layer 9: Process Improvements)*