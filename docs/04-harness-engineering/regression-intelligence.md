# Regression Intelligence Engine

The **Regression Intelligence Engine (RIE)** is a specialized subsystem of the Engineering Kernel that detects, analyzes, and mitigates regressions—defects that re‑appear after a change, configuration update, or dependency upgrade. Unlike general failure detection, the RIE focuses on *known‑bad* behaviors that were previously eliminated, ensuring that improvements are not inadvertently undone.

---

## Purpose

- Detect when a previously resolved fault signature reappears.  
- Correlate the regression with recent changes (code, config, data, environment).  
- Provide root‑cause insight that distinguishes a true regression from a coincident new fault.  
- Automatically trigger protective actions (e.g., rollback, feature flag disable) and feed lessons into the Organizational Memory.

---

## Core Functions

| Function | Description | Input | Output |
|----------|-------------|-------|--------|
| **Baseline Maintenance** | Stores approved “good‑behavior” signatures for each known failure mode (error type, stack‑trace pattern, metric deviation). | Closed `FailureInsight`s from the FIE, regression test suites. | `RegressionBaseline` (fingerprint, associated FixID, verification criteria). |
| **Monitoring & Detection** | Continuously compares live telemetry, logs, and test results against the baseline library. | Event stream, metric windows, nightly/continuous test results. | `RegressionAlert` (matched baseline, confidence, observed delta). |
| **Change Correlation** | Identifies the set of changes (commits, config updates, dependency bumps, infrastructure modifications) that occurred within a look‑back window preceding the alert. | Git/DVCS logs, CI/CD deployment records, configuration store, container image tags. | `ChangeSet` (list of change items with timestamps and authors). |
| **Probabilistic Attribution** | Computes the likelihood that each change caused the regression using techniques such as blame‑shifting, diff‑impact scoring, and causal inference. | `RegressionAlert`, `ChangeSet`, historical impact data. | `RegressionCause` (change_id, probability, supporting_evidence). |
| **Impact Analysis** | Evaluates the potential mission, safety, and cost impact of the regression using the same impact model as the FIE. | `RegressionAlert`, baseline severity. | `RegressionImpact`. |
| **Remediation Recommendation** | Suggests concrete actions: revert the offending change, apply a targeted fix, toggle a feature flag, or update the baseline if the behavior is now deemed acceptable. | `RegressionCause`, `RegressionImpact`. | `RegressionRemediation` (action_type, description, priority). |
| **Verification & Closure** | After a remediation is applied, verifies that the regression signature disappears and that no new issues are introduced. | Post‑remediation telemetry, regression test suite. | `RegressionOutcome` (status, effectiveness, lessons learned). |
| **Learning Update** | Generates an Adaptive Rule or a new baseline entry to prevent similar regressions in the future (e.g., enforce a specific test, add a guard clause). | Closed `RegressionOutcome`. | `PreventiveRule` or updated `RegressionBaseline`. |

---

## Data Models (Simplified)

```json
// RegressionBaseline (stored after a fix is validated)
{
  "id": "RB-2025-07-15-001",
  "fingerprint": {
    "error_type": "TimeoutException",
    "stacktrace_hash": "a1b2c3d4",
    "metric_signature": {"latency_p95": ">2s", "error_rate": ">0.01"}
  },
  "associated_fix": {
    "commit_sha": "a4f1c2e",
    "description": "Increased timeout for external API call"
  },
  "verification": {
    "test_suite": "timeout_regression_suite",
    "passed_on": "2025-07-16T09:00:00Z"
  }
}

// RegressionAlert
{
  "id": "RA-2025-08-27-004",
  "baseline_id": "RB-2025-07-15-001",
  "observed": {
    "timestamp": "2025-08-27T10:15:00Z",
    "error_type": "TimeoutException",
    "stacktrace_hash": "a1b2c3d4",
    "metrics": {"latency_p95": "2.3s", "error_rate": "0.015"}
  },
  "confidence": 0.96
}

// RegressionCause
{
  "alert_id": "RA-2025-08-27-004",
  "change_id": "commit:d3e9f1a",
  "probability": 0.88,
  "evidence": ["diff shows reduced timeout value", "CI build #1245 introduced change"]
}

// RegressionRemediation
{
  "alert_id": "RA-2025-08-27-004",
  "action": "REVERT",
  "target": "commit:d3e9f1a",
  "reason": "Timeout value reduced from 5s to 2s causing excess failures",
  "priority": "P1",
  "estimated_rollout": "2025-08-27T11:00:00Z"
}
```

---

## Process Flow (Triggered by Anomaly Detection)

1. **Baseline Maintenance** – Whenever the FIE marks a failure as *resolved* and the associated fix is merged, the RIE creates a `RegressionBaseline` that captures the exact failure fingerprint (error type, stack‑trace hash, metric thresholds) and links it to the fixing commit or configuration change.  
2. **Continuous Monitoring** – The RIE subscribes to the same event streams as the FIE (errors, metric SLA breaches, health‑check failures). For each incoming symptom, it computes a fingerprint and looks up matches in the baseline library.  
3. **Alert Generation** – If a match exceeds a confidence threshold (e.g., > 0.90), a `RegressionAlert` is emitted.  
4. **Change Correlation** – The engine queries the version‑control and deployment systems for all changes that occurred within a configurable look‑back (default: 4 hours) before the alert timestamp.  
5. **Probabilistic Attribution** – Using a weighted scoring model (touch‑point analysis, historical impact of similar changes, code‑ownership heuristics), each change receives a probability of being the root cause. The highest‑scoring change(s) are flagged as `RegressionCause`.  
6. **Impact Analysis** – The associated baseline’s severity (from the original failure) is reused to estimate the regression’s impact.  
7. **Remediation Recommendation** – Based on the nature of the causing change, the RIE suggests one of:  
   - **Revert** (if the change is directly responsible and easily rolled back).  
   - **Hot‑fix** (apply a compensating patch without reverting).  
   - **Feature‑Flag Disable** (if the change is behind a flag).  
   - **Baseline Update** (if the observed behavior is now deemed acceptable and the original fault was mischaracterized).  
8. **Verification & Closure** – After the remediation is applied, the RIE watches for the disappearance of the matched fingerprint. It also runs a targeted regression‑test suite to ensure no new side‑effects. Once clean for a confirmation window, the incident is marked `RESOLVED` and a `RegressionOutcome` is logged.  
9. **Learning Update** – If the regression exposed a missing test or a gap in defensive programming, the RIE emits a `PreventiveRule` (e.g., “Add unit test for timeout values > 0”) or updates the corresponding baseline to tighten the acceptance criteria. This knowledge flows into the Organizational Memory and may become a new gate in the CI pipeline.

---

## Integration Points

- **Event Bus**: same as FIE for error/metric signals.  
- **Version Control System (VCS)**: reads commit metadata, diff lines, and pull‑request descriptions.  
- **CI/CD System**: fetches build numbers, test results, deployment timestamps.  
- **Configuration Store** (e.g., Consul, Vault, Kubernetes ConfigMaps): tracks changes to env variables, feature flags, resource limits.  
- **Feature Flag Service**: enables quick disable of a offending flag.  
- **Test Management**: links to automated regression test suites; can trigger ad‑hoc test runs.  
- **Notification Channels**: Slack, email, PagerDuty for high‑priority regression alerts.  
- **Artefact Stores**: writes `RegressionBaseline`, `RegressionAlert`, `RegressionCause`, `RegressionRemediation`, `RegressionOutcome` to an append‑only, tamper‑evident log (e.g., write‑ahead log or immutable object storage).  

---

## Example Workflow (Timeout Regression)

1. **Baseline Created** – After fixing a timeout in the *ExternalAPI* call (commit `a4f1c2e`), the RIE stores baseline `RB-2025-07-15-001` with fingerprint: `TimeoutException`, stack‑trace hash `a1b2c3d4`, latency > 2 s, error‑rate > 1 %.  
2. **Monitoring** – On 2025‑08‑27, the system logs a `TimeoutException` with the same stack‑trace hash and latency 2.3 s, error‑rate 0.015 → exceeds thresholds.  
3. **Alert** → `RA-2025-08-27-004` (confidence 0.96).  
4. **Change Correlation** – In the last 4 h, commit `d3e9f1a` reduced the timeout from 5 s to 2 s to “save resources”.  
5. **Attribution** – Score: 0.88 probability that `d3e9f1a` caused the regression (directly modified timeout).  
6. **Impact** – Reuses baseline severity: mission degradation 0.4, cost ≈ $1.2k per hour.  
7. **Remediation** → Recommendation: **REVERT** commit `d3e9f1a` (or restore timeout to 4 s via feature flag).  
8. **Fix Applied** – Release rollback or hot‑restore timeout.  
9. **Verification** – Timeout errors drop to baseline levels; regression test suite passes.  
10. **Outcome** → `RegressionOutcome`: status **RESOLVED**, effectiveness 1.0, lesson: “Timeout values must be governed by a performance‑budget checklist”.  
11. **Learning** → New preventive rule added to CI: “Any change to timeout parameters must pass load‑test validation”.  

---

## Metrics & Effectiveness

- **Mean Time To Detect (MTTD)** – target < 2 min from regression onset to `RegressionAlert`.  
- **Mean Time To Respond (MTTR)** – target < 30 min for P1 regressions (includes investigation and initiation of remediation).  
- **Regression Escape Rate** – % of regressions that reach production without detection; goal < 1 %.  
- **False Positive Rate** – % of alerts that are not true regressions; goal < 3 %.  
- **Average Reduction in Recurrence** – after applying a preventive rule, the observed recurrence of similar regressions should drop by ≥ 80 % over the following quarter.  

---

## Guiding Principles

1. **Immutable Baseline** – Once a failure is marked as fixed, its fingerprint is stored write‑once; any change to the baseline requires explicit review and a new baseline entry.  
2. **Change‑Centric** – Regression analysis always starts from the set of recent modifications; if no changes are found, the event is treated as a new fault (handled by the FIE).  
3. **Automated Attribution, Human‑in‑the‑Loop for Judgement** – The system scores causes but requires a human reviewer to approve high‑impact actions like rollbacks or major refactors.  
4. **Closed‑Loop Verification** – A regression is only considered closed when the signature disappears *and* related health metrics return to baseline for a confirmation window.  
5. **Knowledge Feeds Forward** – Every regression yields either a fix, a refined baseline, or a preventive rule that tightens the development process (test coverage, code review checklist, feature‑gate policy).  

--- 

*End of Regression Intelligence Engine documentation.*