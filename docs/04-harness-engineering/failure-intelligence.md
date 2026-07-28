# Failure Intelligence Engine

The **Failure Intelligence Engine (FIE)** is a core subsystem of the Engineering Kernel that transforms every observed failure into structured, actionable intelligence. Rather than treating failures as isolated bugs to be patched, the FIE ensures that each failure contributes to organizational learning, strengthens invariants, and feeds the continuous improvement loop of the Harness Engineering Operating System (HEOS).

---

## Purpose

- Detect failures as they occur in any harness or kernel service.  
- Classify failures by type, impact, and underlying cause.  
- Surface hidden assumptions and systemic weaknesses.  
- Generate improvement actions that prevent recurrence and strengthen the overall system.  

---

## Core Functions

| Function | Description | Input | Output |
|----------|-------------|-------|--------|
| **Detection** | Subscribes to the Event Bus and monitors logs for error events, exception traces, health‑check failures, and SLA violations. | Raw event stream, log files, metric alerts. | `FailureRecord` (timestamp, source, error_type, stacktrace, context). |
| **Classification** | Maps each `FailureRecord` to a taxonomy (e.g., *ValidationError*, *Timeout*, *ResourceExhaustion*, *LogicFault*, *IntegrityViolation*, *ExternalDependencyFail*). | `FailureRecord`. | `FailureRecord` enriched with `failure_category` and `severity`. |
| **Impact Analysis** | Estimates stakeholder impact (safety, mission readiness, trust, cost) using pre‑defined impact matrices and real‑time telemetry. | `FailureRecord`, stakeholder‑impact model. | `ImpactAssessment` (affected_roles, mission_degradation_score, safety_risk_level, estimated_cost). |
| **Root‑Cause Analysis (RCA)** | Applies a combination of fault‑tree analysis, causal‑graph tracing, and counterfactual reasoning to identify the most probable underlying cause(s). | `FailureRecord`, system state snapshots, recent events, hypothesis generator. | `RootCauseHypothesis` list (cause_description, confidence, supporting_evidence). |
| **Hidden‑Assumption Discovery** | Cross‑references the identified root causes with the current **Assumption Store** to surface assumptions that were violated or were overly optimistic. | `RootCauseHypothesis`, Assumption Store entries. | `AssumptionViolation` (assumption_id, why_violated, confidence). |
| **Knowledge Synthesis** | Creates a structured knowledge artifact (Failure Insight) that captures the failure, its classification, impact, root cause, and violated assumptions. | Outputs of the previous steps. | `FailureInsight` (immutable record, ID, links to evidence, suggested mitigation). |
| **Improvement Recommendation** | Translates each `FailureInsight` into one or more concrete improvement actions (e.g., tighten validation, add timeout, refine assumption, add redundancy, update SOP). | `FailureInsight`. | `ImprovementAction` (action_id, description, priority, owner, target_completion, verification_criteria). |
| **Verification & Closure** | Tracks the implementation and effectiveness of each `ImprovementAction` via follow‑up metrics and regression checks. | `ImprovementAction`, post‑implementation telemetry. | `ActionOutcome` (status, effectiveness_metric, lessons learned). |

---

## Data Models (Simplified)

```json
// FailureRecord
{
  "id": "FR-2025-08-27-001",
  "timestamp": "2025-08-27T14:03:12Z",
  "source_harness": "OutreachGeneration",
  "event_type": "exception",
  "error_type": "NullReferenceException",
  "stacktrace": "...",
  "context": { "prospect_id": "P-1234", "input_fields": {...} }
}

// FailureInsight (immutable)
{
  "id": "FI-2025-08-27-001",
  "failure_id": "FR-2025-08-27-001",
  "category": "LogicFault",
  "severity": "high",
  "impact": {
    "affected_roles": ["trainee", "instructor"],
    "mission_degradation": 0.42,
    "safety_risk": "low",
    "estimated_cost_usd": 1200
  },
  "root_causes": [
    {
      "description": "Missing null‑check on optional sensor field before use in scoring function",
      "confidence": 0.92,
      "evidence": ["stacktrace", "unit‑test‑gap"]
    }
  ],
  "violated_assumptions": [
    {
      "id": "ASSUM-017",
      "statement": "All incoming telemetry fields are guaranteed non‑null by the upstream SignalMonitoring harness",
      "why_violated": "Sensor dropout produces null values under high‑G maneuvers",
      "confidence": 0.88
    }
  ],
  "recommended_actions": [
    {
      "id": "ACT-2025-08-27-001",
      "description": "Add defensive null‑check and default scoring for missing sensor fields",
      "priority": "P1",
      "owner": "OutreachGeneration owner",
      "due": "2025-09-05",
      "verification": "Unit test coverage ≥ 90% for null‑sensor scenarios; no regression in latency"
    }
  ]
}
```

---

## Process Flow (Triggered by an Error Event)

1. **Detection** – Event Bus publishes `error.occurred`; FIE listener captures it and creates a `FailureRecord`.  
2. **Classification** – Looks up error type in the failure taxonomy; assigns `failure_category` and baseline `severity`.  
3. **Impact Analysis** – Queries real‑time KPI dashboard (mission success rate, training throughput) and consults the impact matrix to produce an `ImpactAssessment`.  
4. **Root‑Cause Analysis** –  
   - Retrieves a time‑window of system state (logs, metric snapshots, recent events).  
   - Constructs a causal graph using dependency information from the Service Registry.  
   - Employs heuristic rules (e.g., “null‑reference → missing guard clause”) and, if needed, invokes a lightweight symbolic reasoner to generate ranked `RootCauseHypothesis` candidates.  
5. **Hidden‑Assumption Discovery** – For each hypothesis, queries the Assumption Store for any assumptions that, if false, would enable the cause. Those with high confidence are recorded as `AssumptionViolation`.  
6. **Knowledge Synthesis** – Assembles a `FailureInsight` object, writes it to the immutable **Failure Insight Log** (append‑only, cryptographically hashed).  
7. **Improvement Recommendation** – Maps each violated assumption or root cause to a predefined remediation pattern (e.g., add validation, increase timeout, introduce redundancy, update SOP). Generates one or more `ImprovementAction` entries with priority based on impact × likelihood.  
8. **Verification & Closure** – The responsible harness implements the action; upon deployment, the FIE monitors the relevant metrics and re‑runs the detection pipeline. If the failure signature disappears for a configured observation window, the action is marked **Effective**; otherwise, it triggers a new cycle. All outcomes are stored in the **Improvement Outcome Log**, feeding the Organizational Memory.  

---

## Integration Points

- **Event Bus:** Subscribes to `error.occurred`, `metric.sla_violation`, `health.check.fail`.  
- **Assumption Store:** Reads current assumptions; writes new assumptions when a failure reveals a previously unknown condition (e.g., “sensor can be null during high‑G”).  
- **Knowledge Updater:** Receives `FailureInsight` and `ImprovementAction` to potentially generate ADRs, update runbooks, or trigger model retraining.  
- **Organizational Memory Interface:** Provides read‑only access to historic `FailureInsight` and `ImprovementAction` for trend analysis and onboarding.  
- **Regression Intelligence Engine:** Uses the same failure signatures to detect regressions when a previously fixed issue reappears after a change.  

---

## Example Workflow (Outreach Generation Null‑Reference)

1. **Detection** – An unhandled `NullReferenceException` is logged when the outreach generator attempts to read `sensor_data.altitude`.  
2. **Classification** → `LogicFault`, severity **high**.  
3. **Impact Analysis** – Missed feedback for 12 trainees in the last hour → mission degradation 0.38, safety low.  
4. **Root‑Cause** – Missing null‑check on optional altitude field (confidence 0.91).  
5. **Assumption Check** – Assumption A‑017: “All telemetry fields are non‑null”. Violated → confidence 0.87.  
6. **Insight** – FI‑2025‑08‑27‑001 created, links to the failure record.  
7. **Recommendation** – ACT‑2025‑08‑27‑001: add defensive default value; unit test for missing fields.  
8. **Resolution** – Developer implements fix, CI runs new test, FIE monitors for recurrence. After 24 h with no similar faults, action closed as effective.  

---

## Metrics & Effectiveness

- **Mean Time To Detect (MTTD)** – target < 30 s from fault occurrence to FIE record.  
- **Mean Time To Remediate (MTTR)** – target < 4 h for P1 actions after detection.  
- **Recurrence Rate** – percentage of fires that reappear after closure; goal < 5 % per quarter.  
- **Knowledge Yield** – number of new assumptions, ADRs, or process updates generated per 100 failures; goal ≥ 0.2.  
- **False Positive Rate** – proportion of flagged events that are not true failures; target < 2 %.  

---

## Guiding Principles

1. **Never Waste a Failure** – every error must leave a trace in the Organizational Memory.  
2. **Assumptions are First‑Class Citizens** – failures are the primary vehicle for exposing false or outdated assumptions.  
3. **Blame‑Free Learning** – focus on systemic causes, not individual mistakes.  
4. **Closed‑Loop Verification** – improvements are only considered complete when measurable effect is observed.  
5. **Automation‑First** – detection, classification, and recommendation steps are fully automated; human intervention is reserved for judgment calls on ambiguous root causes.  

--- 

*End of Failure Intelligence Engine documentation.*