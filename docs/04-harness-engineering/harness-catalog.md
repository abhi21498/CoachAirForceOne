# Harness Catalog

This document enumerates the eight core harnesses that comprise the CoachAirForceOne AI‑powered coaching platform. Each harness follows the Universal Harness Pipeline (Intent → Understand → Retrieve Context → Reason → Discover Unknowns → Challenge Assumptions → Generate Evidence → Evaluate Tradeoffs → Decision → Verification → Implementation → Observation → Knowledge Update → Improve Future Harnesses).

---

## 1. Signal Monitoring Harness
**Purpose:** Continuously ingest raw telemetry from training simulators, flight logs, biometric sensors, and after‑action reports to detect salient performance events.  
**Responsibilities:**  
- Normalize heterogeneous data streams.  
- Apply signal processing and anomaly detection to flag deviations from baseline performance.  
- Publish **SignalEvent** objects to the Kernel event bus.  
**Inputs:** Raw simulator streams, sensor logs, manual observer notes.  
**Outputs:** SignalEvent (timestamp, event_type, severity, raw_payload, source_id).  
**Internal Components:** Fetcher, Filter, Scorer, Publisher.  
**Quality Gates:** Signal detection latency < 200 ms; false‑positive rate < 5 %.  
**Failure Modes:** Missed critical events, excessive noise.  
**Knowledge Produced:** Updated baseline models, new anomaly signatures.

---

## 2. Prospect Identification Harness
**Purpose:** Convert SignalEvents into candidate coaching opportunities (e.g., skill gaps, procedural deviations) worthy of deeper analysis.  
**Responsibilities:**  
- Score each SignalEvent against competency frameworks.  
- Rank prospects by impact and urgency.  
- Emit **ProspectCandidate** objects.  
**Inputs:** SignalEvent stream, competency matrices, historical outcome data.  
**Outputs:** ProspectCandidate (prospect_id, signal_ids, score, recommended_focus_area, confidence).  
**Internal Components:** Scorer, RankFilter, Publisher.  
**Quality Gates:** Ranking stability across successive windows > 90 %; coverage of high‑impact signals > 80 %.  
**Failure Modes:** Over‑looking subtle but critical skill degradations.  
**Knowledge Produced:** Updated competency weighting, new prospect categories.

---

## 3. Research Harness
**Purpose:** Gather contextual evidence for each ProspectCandidate from internal knowledge bases, doctrine documents, external research, and past mission reports.  
**Responsibilities:**  
- Retrieve relevant SOPs, training manuals, after‑action reviews.  
- Perform similarity matching and summarization.  
- Attach a **ResearchPack** to the prospect.  
**Inputs:** ProspectCandidate, knowledge base (vector store, document repository), external APIs (e.g., PubMed, defense journals).  
**Outputs:** ResearchPack (candidate_id, extracted_snippets, source_refs, summary, relevance_score).  
**Internal Components:** Retriever, Summarizer, RelevanceFilter, Publisher.  
**Quality Gates:** Retrieval precision@5 > 0.75; summarization faithfulness score > 0.8 (via LLM‑self‑check).  
**Failure Modes:** Missing key doctrine, introducing hallucinated facts.  
**Knowledge Produced:** Updated retrieval indexes, new source credibility metrics.

---

## 4. Outreach Generation Harness
**Purpose:** Produce personalized coaching messages, drill suggestions, or remedial content for each ProspectCandidate based on its ResearchPack.  
**Responsibilities:**  
- Prompt an LLM with prospect profile and research findings.  
- Generate actionable feedback, revised procedures, or micro‑learning nuggets.  
- Emit **OutreachDraft** objects.  
**Inputs:** ProspectCandidate + ResearchPack, style guides, tone preferences.  
**Outputs:** OutreachDraft (draft_id, candidate_id, content, modality, suggested_delivery_time, metadata).  
**Internal Components:** PromptEngine, LLMWrapper, PostProcessor, Publisher.  
**Quality Gates:** Content relevance > 0.8 (expert review); toxicity < 0.01; readability grade appropriate for target rank.  
**Failure Modes:** Overly generic advice, unsafe recommendations.  
**Knowledge Produced:** Prompt template effectiveness logs, user‑feedback correlations.

---

## 5. Human Review Harness
**Purpose:** Provide a structured interface for instructors, supervisors, or peer reviewers to assess, edit, or approve OutreachDrafts before delivery.  
**Responsibilities:**  
- Present draft with provenance (signal, research, generation metadata).  
- Capture decisions: Approve, Edit, Reject, Defer.  
- Record rationale and any modifications.  
- Emit **ReviewDecision** objects.  
**Inputs:** OutreachDraft, reviewer role‑based permissions, historical decision patterns.  
**Outputs:** ReviewDecision (decision_id, draft_id, reviewer_id, action, modified_content, rationale, timestamp).  
**Internal Components:** ReviewUI, DecisionLogger, Publisher.  
**Quality Gates:** Inter‑rater reliability (Cohen’s κ) > 0.7; average review latency < 15 min.  
**Failure Modes:** Reviewer fatigue leading to auto‑approve; bottleneck causing delayed feedback.  
**Knowledge Produced:** Updated reviewer expertise models, common edit patterns.

---

## 6. Conversation Management Harness
**Purpose:** Track multi‑turn coaching dialogues, maintain context, and ensure follow‑up actions are scheduled and completed.  
**Responsibilities:**  
- Link related OutreachDrafts and ReviewDecisions into a **ConversationThread**.  
- Manage state (pending, in‑progress, completed, escalated).  
- Send reminders and track completion of prescribed actions.  
- Emit **ConversationUpdate** events.  
**Inputs:** ReviewDecision, user interaction logs, calendar/service APIs.  
**Outputs:** ConversationUpdate (thread_id, state_change, timestamp, associated_artifacts).  
**Internal Components:** StateMachine, Scheduler, NotificationAdapter, Publisher.  
**Quality Gates:** Thread state transition accuracy > 95 %; reminder delivery success > 98 %.  
**Failure Modes:** Lost context leading to contradictory advice; missed follow‑ups.  
**Knowledge Produced:** Dialogue effectiveness metrics, optimal cadence models.

---

## 7. Feedback/Learning Harness
**Purpose:** Close the loop by capturing outcomes of coaching interactions and updating models, prompts, and knowledge bases.  
**Responsibilities:**  
- Collect post‑intervention performance metrics, trainee self‑assessments, and observer ratings.  
- Compute reward signals for reinforcement learning or supervised fine‑tuning.  
- Trigger model updates, prompt revisions, and knowledge‑base enrichment.  
- Emit **LearningEvent** objects.  
**Inputs:** ConversationUpdate, post‑action telemetry, assessment scores, instructor feedback.  
**Outputs:** LearningEvent (event_id, thread_id, performance_delta, model_update_flag, prompt_update_flag, knowledge_update_flag).  
**Internal Components:** OutcomeCollector, RewardCalculator, ModelTuner, KnowledgeUpdater, Publisher.  
**Quality Gates:** Model performance improvement > 2 % per cycle; knowledge‑base precision/recall > 0.85.  
**Failure Modes:** Catastrophic forgetting, overfitting to narrow feedback set.  
**Knowledge Produced:** Updated model checkpoints, refined prompt templates, new doctrinal insights.

---

## 8. Governance Harness
**Purpose:** Enforce organizational policies, safety constraints, and ethical boundaries across all other harnesses.  
**Responsibilities:**  
- Screen outgoing OutreachDrafts for PII, classified info‑PII, profanity, bias, or policy violations.  
- Enforce rate‑limits, approval workflows, and audit trails.  
- Emit **GovernanceAction** events (allow, block, quarantine, escalate).  
**Inputs:** OutreachDraft, ReviewDecision, policy rule sets, real‑time threat feeds.  
**Outputs:** GovernanceAction (action_id, target_id, decision, reason, timestamp).  
**Internal Components:** PolicyEngine, Sanitizer, RateLimiter, Auditor, Publisher.  
**Quality Gates:** Policy violation detection recall > 0.99; false‑positive block rate < 0.5 %.  
**Failure Modes:** Over‑blocking benign content; under‑detecting policy breaches.  
**Knowledge Produced:** Updated policy rule effectiveness metrics, emerging threat signatures.

---

## Cross‑Cutting Concerns
- **Event Bus:** All harnesses publish and subscribe to strongly‑typed events via the Kernel’s internal publish‑subscribe bus (see `docs/04-harness-engineering/engineering-kernel.md`).  
- **Error Handling:** Unhandled exceptions are captured by the Kernel’s Failure Intelligence Engine and fed into the Organizational Memory for root‑cause analysis.  
- **Versioning:** Each harness artifact is version‑controlled; interface contracts are documented in the LLD and enforced by automated compatibility tests.  

--- 

*End of Harness Catalog.*