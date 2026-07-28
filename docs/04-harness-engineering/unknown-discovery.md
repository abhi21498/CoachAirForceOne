# Unknown Discovery Engine

The **Unknown Discovery Engine (UDE)** is a core subsystem of the Engineering Kernel that systematically uncovers *unknown* aspects of the system, environment, or problem domain and transforms them into known knowledge. Operating on the principle that every engineering activity should move information from the realm of **Unknown Unknowns (UU)** → **Known Unknowns (KU)** → **Known Knowns (KK)**, the UDE ensures that blind spots are continuously illuminated, risks are surface‑levelled, and learning is fed back into the process.

---

## Purpose

- Detect gaps in current understanding (assumptions, data, model coverage, edge cases).  
- Classify each gap as an **Unknown Unknown** (we don’t even know we don’t know it) or a **Known Unknown** (we are aware of a missing piece).  
- Generate concrete *investigation tickets* (spikes, experiments, research tasks) that turn Unknowns into Know‑knowns.  
- Feed discoveries into the Assumption Store, Evidence Log, and Knowledge Base so future iterations benefit from the expanded understanding.  

---

## Core Functions

| Function | Description | Input | Output |
|----------|-------------|-------|--------|
| **Horizon Scanning** | Continuously monitors internal telemetry, external data feeds, and expert inputs for anomalies that do not fit existing models or assumptions. | Event stream, metric trends, logs, external intel feeds, expert notes. | `AnomalyRecord` (description, timestamp, source, deviation metrics). |
| **Pattern Misfit Analysis** | Uses statistical, ML‑based, and rule‑based techniques to detect when observations fall outside the learned confidence intervals of known phenomena. | Historical baselines, models, anomaly records. | `MisfitEvent` with a *novelty score*. |
| **Assumption Gap Analysis** | Compares the current **Assumption Store** against observed evidence to find assumptions that are *unverified*, *untested*, or *potentially false* given new data. | Assumption Store, Evidence Log, 최근 observations. | `UnverifiedAssumption` (assignment ID, confidence gap, suggested test). |
| **Scenario Enumeration** | Generates plausible edge‑case or failure scenarios that are not covered by existing test cases or design documents, using techniques like fault‑injection, chaos probing, and adversarial thinking. | System model, component interfaces, known failure modes. | `ScenarioHint` (description, triggering conditions, expected impact). |
| **Prioritization & Ranking** | Scores each discovered unknown based on potential impact, likelihood of occurrence, and cost of investigation to produce a ranked backlog. | AnomalyRecord, MisfitEvent, UnverifiedAssumption, ScenarioHint, impact model, effort estimates. | `PrioritizedUnknown` (ID, type, score, recommended action). |
| **Investigation Ticket Generation** | Converts a prioritized unknown into an actionable work item (spike, experiment, prototype, literature review) with clear acceptance criteria. | PrioritizedUnknown. | `InvestigationTicket` (title, description, hypothesis, success metric, owner, due date). |
| **Learning Capture** | When an investigation concludes, extracts an investigation, the outcome (confirmed, refuted, or inconclusive) is logged as new knowledge—either a new assumption, a piece of evidence, or an updated model. | Investigation results, evidence collected. | `KnowledgeArtifact` (assumption, evidence entry, model update, SOP change). |
| **Feedback Loop** | New knowledge is fed back into the Assumption Store, Evidence Log, and, where appropriate, the kernel’s reasoning components, reducing the unknown space for future cycles. | KnowledgeArtifact. | Updated internal stores; triggers potential re‑evaluation of open unknowns. |

---

## Data Models (Simplified)

```json
// AnomalyRecord
{
  "id": "AN-2025-08-27-001",
  "timestamp": "2025-08-27T09:12:00Z",
  "source": "Telemetry.PilotStressIndex",
  "description": "Sudden spike to 0.92 during routine maneuver, exceeding 99th‑percentile baseline of 0.68",
  "metrics": { "value": 0.92, "baseline_p99": 0.68, "delta_sigma": 4.2 }
}

// MisfitEvent (output of pattern‑misfit analysis)
{
  "id": "MF-2025-08-27-001",
  "anomaly_id": "AN-2025-08-27-001",
  "model_used": "GaussianMixtureModel_Stress",
  "novelty_score": 0.94,
  "explanation": "Observation lies outside 99.9% confidence interval of all learned clusters."
}

// UnverifiedAssumption
{
  "id": "UA-2025-08-27-001",
  "assumption_id": "ASSUM-042",
  "statement": "Pilot stress never exceeds 0.85 during non‑combat maneuvers",
  "confidence_gap": 0.78,   // confidence dropped from 0.95 to 0.17 after observation
  "suggested_test": "Run high‑G maneuver simulation with telemetry capture"
}

// ScenarioHint
{
  "id": "SH-2025-08-27-001",
  "description": "Loss of GPS combined with high vibration could cause inertial‑navigation drift beyond safety limits",
  "trigger_conditions": ["GPS_denied", "vibration > 5g"],
  "estimated_impact": { "navigation_error_m": 150, "mission_risk": "medium" }
}

// PrioritizedUnknown (example)
{
  "id": "PU-2025-08-27-001",
  "source_type": "MisfitEvent",
  "source_id": "MF-2025-08-27-001",
  "impact_score": 8.5,   // 0‑10 scale based on safety, mission, cost
  "likelihood": 0.42,
  "investigation_cost": 3, // person‑days
  "priority": 0.85 * (8.5 * 0.42) / 3  // simplified formula
}

// InvestigationTicket
{
  "id": "IT-2025-08-27-001",
  "title": "Investigate unexpected pilot stress spikes during routine maneuvers",
  "description": "Determine whether sensor noise, physiological event, or software bug causes the observed >0.9 stress reading.",
  "hypothesis": "The spike is caused by a transient electromagnetic interference affecting the bio‑sensor.",
  "success_criteria": [
    "Identify root cause with ≥80% confidence",
    "Propose mitigation or sensor‑filter update",
    "Update associated assumption if disproved"
  ],
  "owner": "Human‑Performance Team",
  "due": "2025-09-10",
  "type": "SPIKE"
}

// KnowledgeArtifact (after investigation concludes)
{
  "id": "KA-2025-09-05-001",
  "source_investigation": "IT-2025-08-27-001",
  "outcome": "CONFIRMED",
  "finding": "EMI from the aircraft’s power inverter couples into the bio‑sensor leads during high‑thrust phases.",
  "artifact_type": "NEW_ASSUMPTION",
  "content": {
    "assumption_id": "ASSUM-042-NEW",
    "statement": "Bio‑sensor readings may be corrupted by EMI during >80% thrust; shielding or software filtering required."
  },
  "evidence_refs": ["log-file-2025-08-27.bin", "spectrum-analysis.png"]
}
```

---

## Process Flow (Typical Cycle)

1. **Horizon Scanning** – The UDE subsystem listens to the Event Bus, metric streams, and external feeds. Any datum that deviates beyond a configurable *novelty threshold* triggers an `AnomalyRecord`.  
2. **Pattern Misfit Analysis** – Using baselines built from historical normal operation (e.g., Gaussian mixtures, autoencoders, rule ensembles), the system computes a novelty score. High‑scoring anomalies become `MisfitEvent`s.  
3. **Assumption Gap Analysis** – The UDE queries the Assumption Store for any assumptions that, if false, would explain the observed mismatch. For each, it calculates a confidence gap, producing `UnverifiedAssumption` entries.  
4. **Scenario Enumeration** – Leveraging the system architecture model (components, interfaces, failure modes), a lightweight forward‑chaining or Monte‑Sim engine proposes edge‑case scenarios not covered by existing tests, yielding `ScenarioHint`s.  
5. **Aggregation & Scoring** – All candidate unknowns are fed into a scoring function that weights *impact* (derived from the same impact matrices used by FIE/RIE), *likelihood* (based on frequency of similar precursors), and *investigation effort* (estimated person‑days or compute cost). The result is a prioritized list of `PrioritizedUnknown`.  
6. **Ticket Generation** – The top‑N items are turned into concrete `InvestigationTicket`s (spike, experiment, literature review, prototype). Each ticket includes a clear hypothesis, success criteria, owner, and deadline.  
7. **Investigation Execution** – The assigned team carries out the work, collecting evidence, running experiments, or reviewing literature. Results are logged as `InvestigationOutcome`.  
8. **Learning Capture** – If the investigation *confirms* a hypothesis, the outcome may become a new assumption, a piece of evidence, a model update, or an SOP change. If *refuted*, the assumption is strengthened. In either case, a `KnowledgeArtifact` is written to the immutable knowledge log (e.g., `knowledge.log` or an ADR).  
9. **Feedback** – The freshly minted knowledge is written back to the Assumption Store, Evidence Log, and, if applicable, triggers an update to the baseline models used in the Pattern Misfit Analysis step, thus shrinking the unknown space for the next cycle.  
10. **Iteration** – The cycle repeats continuously (or at a configured cadence, e.g., every hour for streaming data, nightly for batch logs).  

---

## Integration Points

- **Event Bus**: Source of telemetry, logs, metric anomalies, and error events for horizon scanning.  
- **Metric Store / Time‑Series DB** (Prometheus, InfluxDB): Provides historical baselines for pattern‑misfit analysis.  
- **Model Registry**: Houses trained models (e.g., autoencoders, clustering) used for novelty detection.  
- **Assumption Store**: Reads current assumptions; writes new or updated assumptions as knowledge artifacts.  
- **Evidence Log**: Appends newly gathered evidence from investigations.  
- **Knowledge Base (ADR / knowledge.log)**: Persists finalized knowledge artifacts.  
- **Issue Tracker / SP System (Jira, Azure Boards, etc.)**: Where `InvestigationTicket` objects are created and tracked.  
- **CI/CD Pipeline**: Can be gated on the resolution of high‑priority unknowns (e.g., block release until critical spike is completed).  
- **Notification Channels**: Slack, email, PagerDuty for high‑impact newly discovered risks.  
- **Security / Threat Intel Feeds**: External inputs for horizon scanning (e.g., CVE feeds, adversary TTP reports).  

---

## Example Workflow (Pilot‑Stress Spike)

1. **Horizon Scanning** – Telemetry shows pilot stress index spiking to 0.92 during a routine low‑level turn, exceeding the 99th‑percentile baseline of 0.68. AnomalyRecord `AN-2025-08-27-001` created.  
2. **Pattern Misfit** – Gaussian mixture model of stress vs. flight phase yields novelty 0.94 → `MisfitEvent MF-2025-08-27-001`.  
3. **Assumption Gap** – Queries Assumption Store; finds `ASSUM-042`: “Pilot stress never exceeds 0.85 during non‑combat maneuvers.” Confidence drops from 0.95 → 0.17 → `UnverifiedAssumption UA-2025-08-27-001`.  
4. **Scenario Enumeration** – Model suggests possible EMI from avionics or sensor dropout → `ScenarioHint SH-2025-08-27-001`.  
5. **Scoring** – Impact (safety, mission) = 8, likelihood = 0.4, investigation cost = 2 pd → priority 0.85.  
6. **Ticket Generation** – Creates `InvestigationTicket IT-2025-08-27-001`: “Investigate EMI hypothesis”.  
7. **Investigation** – Team isolates the bio‑sensor, runs spectrum analysis, finds 2.4 MHz interference coinciding with inverter switching.  
8. **Outcome** – Hypothesis confirmed; produces `KnowledgeArtifact KA-2025-09-05-001`: new assumption `ASSUM-042-NEW` stating EMI susceptibility and recommending hardware shielding + software notch filter.  
9. **Feedback** – New assumption written to Assumption Store; evidence logged; the anomaly detection model is retrained to treat EMI‑corrupted spikes as known patterns (thus reducing future novelty scores).  
10. **Loop Closed** – Subsequent similar spikes now generate lower novelty scores, being caught by existing rules rather than the UDE.

---

## Metrics & Effectiveness

- **Mean Time To Detect (MTTD) Unknown** – target < 5 min for streaming anomalies, < 1 h for batch log scans.  
- **Mean Time To Investigate (MTTI)** – target ≤ 3 days for P1 unknowns (high impact, moderate likelihood).  
- **Unknown‑to‑Known Conversion Rate** – % of investigated unknowns that result in a new knowledge artifact (assumption, evidence, model update). Goal ≥ 70 % per quarter.  
- **False Positive Rate** – % of investigated unknowns that turn out to be noise or already known. Goal ≤ 15 %.  
- **Risk Reduction** – Decrease in the number of high‑impact, unknown‑origin incidents per quarter (tracked via Post‑Incident Reviews). Target ↓ 30 % QoQ.  
- **Knowledge Growth** – Number of new assumptions, evidence items, or model updates added to the organizational knowledge base per month.  

---

## Guiding Principles

1. **Systematic Curiosity** – Treat every deviation as a potential learning signal, not just noise.  
2. **Assume Ignorance** – Start from the premise that our current model is incomplete; actively seek to falsify it.  
3. **Evidence‑First** – Any promoted unknown must be backed by observable data; speculation without data stays in the “idea” bucket.  
4. **Iterative Refinement** – Each cycle shrinks the unknown space; the process never truly ends, but the rate of discovery should decline as understanding deepens.  
5. **Blame‑Free Exploration** – Investigations are about learning, not assigning fault; celebrate the surfacing of ignorance as an opportunity to improve.  
6. **Actionable Output** – Every discovered unknown must culminate in a concrete, trackable investigation ticket with defined exit criteria.  
7. **Feedback to Core Loops** – New knowledge directly feeds the Assumption Store, Evidence Log, and the reasoning components of the Universal Harness Loop, ensuring the entire engine becomes smarter over time.  

--- 

*End of Unknown Discovery Engine documentation.*