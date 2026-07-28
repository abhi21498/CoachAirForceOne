# Intent Document

## Project Vision
Build **CoachAirForceOne** — an AI-powered coaching platform for Air Force personnel that continuously assesses skills, generates personalized feedback, supports mission planning, and enables after-action reviews — all governed by the Harness Engineering Operating System (HEOS) to ensure traceability, explainability, and continuous organizational learning.

## Success Metrics (SMART Goals)

| Metric | Target | Measurement Method | Timeline |
|--------|--------|-------------------|----------|
| Coaching feedback delivery latency | < 5 seconds end-to-end | Telemetry from Event Bus | M14 integration test |
| Skill assessment accuracy (vs. expert baseline) | ≥ 90% correlation | Validation against instructor ratings | M16 acceptance test |
| Automated feedback acceptance rate (human review) | ≥ 85% approve without edits | Human Review Harness decision logs | M16 acceptance test |
| System uptime (coaching availability) | ≥ 99.5% | Health check /metrics endpoint | M15 deployment |
| Regression escape rate | < 1% per quarter | Regression Intelligence Engine logs | Ongoing |
| Knowledge capture rate | ≥ 1 ADR or knowledge artifact per milestone | ADR count, knowledge.log entries | Per milestone |
| Invariant violation detection | 100% of violations caught pre-deployment | Failure Intelligence Engine alerts | M14 integration test |

## Stakeholders & Priorities

| Stakeholder | Role | Priority |
|-------------|------|----------|
| Air Force Training Command | Sponsor / Requirements owner | P0 |
| Instructor Pilots / Coaches | End users (human-in-the-loop reviewers) | P0 |
| Trainees (Airmen) | End users (recipients of coaching) | P0 |
| Safety & Compliance Office | Governance / policy enforcement | P0 |
| Platform Engineering Team | Build / operate / maintain | P1 |
| Data / ML Team | Model development, feedback learning | P1 |

## Scope (In-Scope for MVP)
- Signal Monitoring from simulator telemetry & biometric sensors
- Prospect Identification → skill-gap candidates
- Research Harness → doctrine, SOP, historical mission retrieval
- Outreach Generation → personalized coaching messages / drill recommendations
- Human Review → instructor approve/edit/reject before delivery
- Conversation Management → multi-turn coaching dialogues
- Feedback/Learning → outcome capture, model/prompt updates
- Governance → PII screening, classification handling, rate limits, audit trail

## Out-of-Scope (Future Increments)
- Real-time in-cockpit AR/VR overlay
- Multi-domain (space, cyber) integration
- Autonomous mission execution (no human-in-the-loop)
- Cross-classification data fusion beyond current SSE/above-top-secret

## Constraints
- **Model-agnostic**: Must support swapping LLM providers (OpenAI, Anthropic, local GGUF, etc.) without harness changes
- **Air-gapped deployable**: No external network calls in production; all models/inference local
- **Classification-aware**: Handle UNCLASSIFIED through TOP SECRET//SCI with appropriate data guards
- **Auditability**: Every AI decision traceable to intent → evidence → decision → knowledge update
- **Human-in-the-loop mandatory**: No coaching output reaches trainee without Human Review Harness approval

## Non-Functional Requirements (High-Level)
| Category | Requirement |
|----------|-------------|
| Latency | End-to-end coaching cycle < 30s (excluding human review) |
| Throughput | Support 500 concurrent trainees |
| Security | FIPS 140-2 encryption at rest/in transit; zero-trust architecture |
| Explainability | Every AI output includes rationale, source refs, confidence |
| Extensibility | New harnesses addable without Kernel modification |
| Observability | Full distributed tracing (OpenTelemetry), Prometheus metrics, structured JSON logs |

## Acceptance Criteria (Project-Level)
1. All 8 harnesses implemented, unit-tested (≥90% coverage), integration-tested (E2E flow passing)
2. Engineering Kernel services operational and verified via contract tests
3. Failure Intelligence, Regression Intelligence, Unknown Discovery engines producing artifacts
4. All invariants enforced by Governance Harness; zero invariant violations in acceptance suite
5. ADR log populated for every architectural decision; knowledge.log capturing lessons each milestone
4. Deployment to air-gapped staging environment successful; health checks green
5. Demo: Simulated trainee session produces approved coaching feedback within latency budget