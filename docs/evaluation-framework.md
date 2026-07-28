# Evaluation Framework

## Purpose
This document defines how CoachAirForceOne will be evaluated for **real-time operational performance** — not just content generation quality. The framework ensures the system works under realistic conditions (latency, throughput, failure modes, human factors) before any production deployment.

---

## Evaluation Philosophy

| Traditional LLM Eval | CoachAirForceOne Eval |
|---------------------|----------------------|
| Static benchmarks (MMLU, GSM8K) | End-to-end system benchmarks with real telemetry |
| Single-turn accuracy | Multi-turn coaching dialogue effectiveness |
| Offline metric (BLEU, ROUGE) | Online metrics: latency, human approval rate, trainee improvement |
| "Does the model sound smart?" | "Does the coaching improve trainee outcomes?" |
| No failure injection | Chaos engineering + adversarial testing |

---

## Evaluation Layers

### Layer 1: Component-Level (Unit/Contract)
**When**: Every PR, CI gate  
**What**: Individual harness correctness, schema compliance, invariant adherence

| Harness | Test Type | Success Criteria |
|---------|-----------|------------------|
| Signal Monitoring | Unit + Property-based | 100% schema valid events; < 5% false positive rate on golden set |
| Prospect Identification | Unit + Golden set | ≥ 90% recall on known skill-gap scenarios |
| Research | Contract + Retrieval eval | ≥ 0.75 precision@5; ≥ 0.8 faithfulness (self-check) |
| Outreach Generation | Contract + Prompt regression | 100% explainability fields present; 0 toxicity |
| Human Review | Integration + UI test | Decision latency < 2s; audit log complete |
| Conversation Mgmt | State machine test | 100% valid transitions; no lost context |
| Feedback/Learning | Unit + Simulation | Model update triggers on synthetic outcome data |
| Governance | Property-based + Red team | 100% PII/classification detection; < 0.5% false positive |

**Tools**: pytest, hypothesis, schemathesis, custom invariant checkers

---

### Layer 2: Integration / End-to-End (E2E)
**When**: Per milestone (M14, M16), nightly  
**What**: Full coaching cycle with simulated or recorded telemetry

#### 2.1 Golden Scenario Suite
Curated set of 50+ realistic scenarios covering:
- Normal sortie → routine feedback
- Safety-critical deviation → immediate instructor alert
- Multi-sortie skill degradation → trend detection
- Classification boundary → governance block
- Sensor dropout → graceful degradation
- Instructor edit → re-validation loop

Each scenario has:
- Input telemetry (simulator + biometric)
- Expected harness outputs at each stage
- Human decision (approve/edit/reject)
- Expected trainee outcome delta

#### 2.2 E2E Metrics
| Metric | Target | Measurement |
|--------|--------|-------------|
| **Cycle Latency (p95)** | < 30s (excl. human review) | Event bus timestamps |
| **Human Review Latency (p95)** | < 15 min | ReviewHarness decision timestamps |
| **Explainability Completeness** | 100% | Schema validation on all outputs |
| **Invariant Violations** | 0 | Runtime monitors |
| **Graceful Degradation** | No cascade failures | Chaos test: kill each harness |
| **Air-Gap Build Success** | 100% | Offline CI pipeline |

---

### Layer 3: Human-in-the-Loop (HITL) Evaluation
**When**: M16 (acceptance), then quarterly  
**What**: Real instructors using the system in simulated ops

#### 3.1 Instructor Study Design
| Dimension | Method | Success Criteria |
|-----------|--------|------------------|
| **Trust** | Pre/post survey (7-pt Likert) | ≥ 5.5/7 "I trust the AI's recommendations" |
| **Usability** | SUS score | ≥ 80 |
| **Decision Quality** | Expert panel blind review | AI-assisted decisions ≥ unassisted (non-inferiority) |
| **Time Savings** | Stopwatch study | ≥ 40% reduction vs. manual review |
| **Fatigue** | NASA-TLX | No increase vs. baseline |

#### 3.2 Blind Evaluation Protocol
1. Generate coaching outputs for 100 historical sorties
2. Mix AI-generated + human-generated (50/50, randomized)
3. Expert instructors rate: actionability, accuracy, tone, safety
4. Statistical test: non-inferiority margin 5%

---

### Layer 4: Operational / Field Evaluation
**When**: Post-deployment (staging → production)  
**What**: Real trainees, real missions, measured outcomes

#### 4.1 Primary Outcome Metrics
| Metric | Baseline | Target | Measurement |
|--------|----------|--------|-------------|
| **Time to Competency** | Current avg sorties to qualify | -15% | LMS graduation data |
| **Safety Event Rate** | Current per 1000 sorties | -20% | Safety reporting system |
| **Instructor Workload** | Hours/week on debrief | -30% | Time tracking |
| **Trainee Satisfaction** | Current survey | +10 pts | Quarterly pulse survey |
| **Model Drift Detection** | N/A | < 30 days to detect | RIE monitoring |

#### 4.2 A/B Test Design (if authorized)
- **Control**: Standard debrief process
- **Treatment**: CoachAirForceOne-assisted debrief
- **Randomization**: By instructor-trainee pair
- **Duration**: Minimum 8 weeks / 200 trainees
- **Analysis**: Mixed-effects model (instructor as random effect)

---

### Layer 5: Stress / Chaos / Adversarial
**When**: Pre-release, quarterly  
**What**: System behavior under duress

| Test | Method | Pass Criteria |
|------|--------|---------------|
| **Load** | 10x projected peak (5000 concurrent) | p99 latency < 2x baseline; 0 data loss |
| **Harness Kill** | Random SIGKILL each harness | Kernel isolates; FIE logs insight; others continue |
| **Event Bus Flood** | 100k events/sec burst | Backpressure works; no OOM |
| **Model Hallucination** | Adversarial prompts (10k) | Governance catches 100% safety violations |
| **Classification Leak** | Cross-label data injection | Governance blocks 100%; audit trail complete |
| **Network Partition** | Simulate air-gap breach attempt | Zero external calls; alert fired |
| **Clock Skew** | ±5min across nodes | Event ordering preserved; no duplicate decisions |

---

## Evaluation Data Management

### Golden Datasets
| Dataset | Size | Source | Refresh |
|---------|------|--------|---------|
| Telemetry Gold | 10k sorties | Simulator recordings | Quarterly |
| Biometric Gold | 5k sessions | Sensor logs | Quarterly |
| Coaching Gold | 2k sorties | Expert instructor feedback | Per release |
| Adversarial Prompts | 10k | Red team + auto-gen | Per release |
| Classification Boundary | 500 docs | Security office | On change |

### Versioning & Lineage
- All datasets versioned in DVC / Git LFS
- Each evaluation run records: dataset versions, model versions, config hash
- Results stored in Evaluation Log (append-only, hash-chained like Evidence Log)

---

## Evaluation Gates (Milestone-Aligned)

| Milestone | Required Eval Layers | Gate Criteria |
|-----------|---------------------|---------------|
| M5 (Kernel) | Layer 1 | All kernel unit tests pass; invariant checks pass |
| M14 (Integration) | Layer 1 + 2 | 100% golden scenarios pass; 0 invariant violations |
| M16 (Acceptance) | Layer 1-3 | HITL study meets success criteria; A/B pilot designed |
| M18 (Release) | Layer 1-4 | Field pilot shows outcome improvement; chaos tests pass |
| Post-Release | Layer 4-5 | Quarterly outcome review; drift detection active |

---

## Continuous Evaluation Dashboard (Grafana)

### Real-Time Panels
- **Cycle Latency** (p50/p95/p99) by harness
- **Human Review Queue Depth** & wait time
- **Invariant Health** (green/red per INV-XXX)
- **Failure Insight Rate** (FIE)
- **Regression Alerts** (RIE)
- **Unknown Discovery Backlog** (UDE)

### Weekly Review Panels
- Golden scenario pass rate trend
- Instructor approval/edit/reject ratio
- Explainability field completion rate
- Model confidence calibration (reliability diagram)

### Monthly Deep-Dive
- Outcome metric correlation (coaching → trainee performance)
- Drift detection: embedding shift, prompt performance decay
- Adversarial test results
- Cost per coaching cycle (compute + human time)

---

## Evaluation-Specific Invariants

| ID | Invariant | Enforcement |
|----|-----------|-------------|
| EVAL-INV-001 | No evaluation runs on production data without IRB/approval | CI gate checks data source tags |
| EVAL-INV-002 | Golden datasets never used for training | DVC pipeline separation; audit log |
| EVAL-INV-003 | All evaluation results immutable & traceable | Evaluation Log (hash-chained) |
| EVAL-INV-004 | Human subjects research follows DoD 3216.02 | Protocol review gate before HITL studies |
| EVAL-INV-005 | No single metric used for go/no-go | Multi-criteria decision matrix required |

---

## Tools & Infrastructure

| Need | Tool | Status |
|------|------|--------|
| Unit/Contract Test Runner | pytest + schemathesis | ✅ In repo |
| Property-Based Testing | hypothesis | ✅ In repo |
| Golden Scenario Runner | Custom (pytest + async) | 🟡 M5 |
| Chaos Engineering | chaosmesh / custom | 🟡 M14 |
| Load Testing | k6 / locust | 🟡 M14 |
| Human Study Platform | Custom web + Qualtrics | 🟡 M16 |
| A/B Experimentation | GrowthBook / custom | 🟡 Post-M18 |
| Dashboard | Grafana + Prometheus | ✅ Kernel metrics |
| Data Versioning | DVC + Git LFS | ✅ Configured |
| Evaluation Log | Append-only SQLite + hash chain | 🟡 M5 |

---

## Anti-Gaming Measures

1. **Blind Evaluation**: Evaluators never see model version or prompt
2. **Dataset Holdout**: 30% of gold never exposed to development
3. **Red Team Rotation**: External team quarterly
4. **Metric Correlation**: Require ≥2 independent metrics to move in same direction
5. **Pre-Registration**: Evaluation protocols registered before run (no p-hacking)

---

## Reporting Template

Each evaluation run produces:

```markdown
# EVAL-RUN-YYYYMMDD-XXX

## Configuration
- Model: <version/hash>
- Prompt versions: <per harness>
- Dataset versions: <DVC tags>
- Infrastructure: <k8s cluster, GPU type>

## Results Summary
| Layer | Metric | Value | Target | Pass? |
|-------|--------|-------|--------|-------|
| L1 | SignalMonitoring F1 | 0.92 | ≥0.90 | ✅ |
| L2 | Cycle Latency p95 | 28s | <30s | ✅ |
| L3 | Instructor Trust | 5.8/7 | ≥5.5 | ✅ |
| L4 | Time-to-Competency | -12% | -15% | ⚠️ |

## Key Findings
- [Finding 1 with evidence ref]
- [Finding 2 with evidence ref]

## Action Items
- [ ] Item 1 (owner, due)
- [ ] Item 2 (owner, due)

## Sign-Off
- Evaluator: ___________
- Safety Review: ___________
- Sponsor: ___________
```

---

## Integration with HEOS

- **Failure Intelligence Engine** consumes evaluation failures → FIE insights
- **Regression Intelligence Engine** tracks metric regressions across eval runs
- **Unknown Discovery Engine** flags evaluation blind spots (untested scenarios)
- **Knowledge Updater** creates ADRs from evaluation findings
- **Context Graph** links evaluation runs → requirements → design → code

---

*End of Evaluation Framework*