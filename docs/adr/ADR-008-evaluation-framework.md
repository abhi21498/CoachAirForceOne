# ADR-008: Real-Time Operational Evaluation Framework

## Status
Accepted

## Date
2026-07-25

## Context
Evaluation must measure operational performance (latency, approval rates, trainee outcomes) not just content generation quality.

## Decision
4-layer evaluation model with continuous pipeline:

### Layer 1: Component Quality (M5-M13)
- Unit test coverage ≥90%
- Contract compliance (interface tests)
- Property-based testing (Hypothesis)

### Layer 2: Integration Quality (M14)
- End-to-end scenario tests
- Event bus latency & throughput
- Cross-harness data integrity

### Layer 3: Operational Performance (M16-M18)
- Real-time metrics:
  - Signal→Draft latency p99 < 200ms
  - Human review approval rate > 85%
  - Governance false positive rate < 5%
  - Trainee outcome improvement > 10%
- 30% holdout protocol for trainee data
- Continuous evaluation pipeline (not batch)

### Layer 4: Mission Effectiveness (Post-deployment)
- Air Force trainee competency improvement
- Instructor Pilot workload reduction
- Safety incident reduction
- Cost per trained trainee

## Holdout Protocol
- 30% of trainee data held out from learning loop
- Used only for unbiased evaluation
- Rotated quarterly

## Red-Teaming
- Adversarial inputs injected continuously
- PII injection attempts
- Classification boundary probes
- Toxicity/bias injection
- Rate limit evasion attempts

## Consequences
- Evaluation separate from methodology (HEOS quality gates)
- Operational metrics drive learning loop priorities
- Holdout prevents overfitting to training data
- Red-teaming validates governance robustness

## Alternatives Considered
- Content-only evaluation (BLEU, ROUGE): Rejected - doesn't measure operational value
- Batch evaluation: Rejected - no continuous improvement
- No holdout: Rejected - overfitting risk

## Related
- docs/evaluation-framework.md
- docs/04-harness-engineering/failure-intelligence.md (red-team integration)
- docs/04-harness-engineering/unknown-discovery.md (holdout protocol)