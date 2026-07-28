# System Context Diagram (C4 Level 1)

## Overview
This document contains the System Context Diagram for CoachAirForceOne at C4 Level 1, showing the platform as a single system in its operational environment with all external actors and systems.

---

## Mermaid Diagram

```mermaid
C4Context
    title System Context Diagram for CoachAirForceOne

    Enterprise_Boundary(b0, "Air Force Training Enterprise (SIPRNet)") {
        Person(ip, "Instructor Pilot", "Reviews & approves AI-generated coaching")
        Person(sv, "Supervisor IP", "Manages IP workload, escalations")
        Person(sf, "Safety Officer", "Defines governance policies, reviews blocks")
        Person(tr, "Trainee", "Receives coaching, acknowledges drills")
        Person(sa, "System Admin", "Deploys, operates, monitors platform")
        Person(ml, "ML Engineer", "Develops prompts, swaps models, A/B tests")
    }

    System_Boundary(sys, "CoachAirForceOne Platform") {
        System(caf, "CoachAirForceOne", "AI-powered coaching platform with 8 harnesses orchestrated via Engineering Kernel")
    }

    System_Ext(sim, "Flight Simulator", "Outputs telemetry (position, orientation, controls) via DIS/HLA gRPC")
    System_Ext(bio, "Biometric Gateway", "Streams HR, HRV, GSR at 10 Hz via BLE → JSON")
    System_Ext(deb, "Debrief System", "Ingests coaching delivery acknowledgments; displays coaching in AAR")
    System_Ext(lms, "Learning Management System", "Provides trainee roster, competency records; receives outcome scores")
    System_Ext(c2isr, "C2ISR / Debrief DB", "Post-mission outcomes: scores, safety events, instructor notes")
    System_Ext(doctrine, "Doctrine Repository", "AFMAN/AFI/T.O. corpus (PDF → text extracted, vectorized)")
    System_Ext(iam, "Enterprise IAM (Keycloak/OIDC)", "Authentication & RBAC for all human actors")
    System_Ext(vault, "Secrets Manager (Vault/SealedSecrets)", "LLM API keys, DB passwords, TLS certs")
    System_Ext(monitoring, "Observability Stack (Prometheus/Grafana/Loki/Tempo)", "Metrics, logs, traces, alerts")

    Rel(ip, caf, "Reviews/approves/edits coaching drafts", "HTTPS/mTLS")
    Rel(sv, caf, "Monitors queues, escalations", "HTTPS/mTLS")
    Rel(sf, caf, "Manages policies, reviews blocks", "HTTPS/mTLS")
    Rel(tr, caf, "Receives coaching, acknowledges drills", "HTTPS/mTLS (via Debrief)")
    Rel(sa, caf, "Deploys, configures, monitors", "HTTPS/mTLS, kubectl")
    Rel(ml, caf, "Manages prompts, models, experiments", "HTTPS/mTLS, GitOps")

    Rel(sim, caf, "Telemetry stream (gRPC/protobuf)", "DIS/HLA over TLS")
    Rel(bio, caf, "Biometric stream (JSON/10Hz)", "BLE Gateway → TLS")
    Rel(deb, caf, "Coaching delivery + ACK", "REST/mTLS")
    Rel(lms, caf, "Roster, competencies; outcome scores", "REST/mTLS, batch CSV")
    Rel(c2isr, caf, "Mission outcomes (score, events)", "REST/mTLS, batch")
    Rel(doctrine, caf, "Document corpus (periodic ingest)", "S3/NFS → ETL")
    Rel(iam, caf, "AuthN/AuthZ tokens", "OIDC/mTLS")
    Rel(vault, caf, "Secrets at deploy/runtime", "Vault API/mTLS")
    Rel(caf, monitoring, "Metrics, logs, traces", "OTLP, Prometheus scrape")

    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```

---

## Element Descriptions

### Internal System: CoachAirForceOne
| Attribute | Value |
|-----------|-------|
| **Type** | Software System |
| **Description** | 8 harnesses (Signal Monitoring, Prospect ID, Research, Outreach, Human Review, Conversation Mgmt, Feedback/Learning, Governance) orchestrated by Engineering Kernel (Intent Store, Assumption Store, Evidence Log, Reasoning Engine, Decision Maker, Knowledge Updater, Service Registry, Event Bus, FIE, RIE, UDE) |
| **Technology** | Python 3.11+, Kubernetes (k3s/OpenShift), Kafka/Redis Streams, Qdrant/FAISS, llama.cpp/vLLM, OpenTelemetry |
| **Deployment** | Air-gapped (SIPRNet); offline bundle via diode; GitOps (ArgoCD) |
| **Classification** | SECRET//SIPR (MVP); no TS/SCI data |

### External Actors
| Actor | Role | Interaction |
|-------|------|-------------|
| Instructor Pilot | Primary reviewer | Approves/edits/rejects coaching drafts via web UI |
| Supervisor IP | Workload manager | Views IP queues, handles escalations |
| Safety Officer | Policy owner | Writes Rego policies, reviews Governance blocks |
| Trainee | Coaching recipient | Receives coaching in debrief UI, acknowledges drills |
| System Admin | Platform operator | Deploys offline bundle, monitors health |
| ML Engineer | Model/prompt developer | Manages prompt versions, swaps LLM providers, runs A/B |

### External Systems
| System | Type | Data Flow | Protocol | Classification |
|--------|------|-----------|----------|----------------|
| Flight Simulator | Real-time source | Telemetry → CoachAirForceOne | DIS 7.0 / HLA gRPC over TLS | SECRET |
| Biometric Gateway | Real-time source | HR/HRV/GSR → CoachAirForceOne | BLE → JSON over TLS | SECRET |
| Debrief System | Delivery target | Coaching + ACK ↔ CoachAirForceOne | REST over mTLS | SECRET |
| LMS | Record system | Roster, competencies →; Outcomes ← | REST + batch CSV over mTLS | SECRET |
| C2ISR / Debrief DB | Outcome source | Post-mission scores, events → | REST + batch over mTLS | SECRET |
| Doctrine Repository | Knowledge source | PDF corpus → CoachAirForceOne (periodic ETL) | S3/NFS → internal pipeline | UNCLASS→SECRET |
| Enterprise IAM | Identity | OIDC tokens for all human access | OIDC over mTLS | SECRET |
| Vault/SealedSecrets | Secrets | API keys, certs, passwords → runtime | Vault API over mTLS | TOP SECRET (key material) |
| Observability Stack | Monitoring | Metrics, logs, traces ← CoachAirForceOne | OTLP, Prometheus scrape | SECRET |

---

## Data Flows Summary

| Flow | Direction | Frequency | Volume | Criticality |
|------|-----------|-----------|--------|-------------|
| Simulator telemetry | Ext → Int | Continuous (10 Hz/entity) | ~50 MB/hr/sortie | P0 (loss = no coaching) |
| Biometric stream | Ext → Int | Continuous (10 Hz) | ~5 MB/hr/trainee | P1 (degraded mode without) |
| Coaching draft | Int → Ext (IP) | Per prospect (~10-50/hr) | ~5 KB each | P0 (core function) |
| Review decision | Ext (IP) → Int | Per draft | ~2 KB each | P0 (blocks delivery) |
| Delivered coaching | Int → Ext (Debrief) | Per approved draft | ~10 KB each | P0 (trainee sees) |
| Mission outcomes | Ext (C2ISR/LMS) → Int | Post-sortie (batch) | ~100 KB/sortie | P0 (learning loop) |
| Doctrine ingest | Ext → Int | Daily/weekly batch | ~2 GB full corpus | P1 (staleness degrades RAG) |
| Observability | Int → Ext | Continuous | ~1 GB/day | P1 (ops visibility) |

---

## Security Boundaries

```
┌─────────────────────────────────────────────────────────────────┐
│                    SIPRNet (SECRET)                             │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              CoachAirForceOne Platform                  │   │
│  │  ┌─────────────┐ ┌─────────────┐ ┌─────────────────┐   │   │
│  │  │   Kernel    │ │  Harnesses  │ │  Event Bus      │   │   │
│  │  │  (8 svcs)   │ │  (8 svcs)   │ │  (Kafka/Redis)  │   │   │
│  │  └─────────────┘ └─────────────┘ └─────────────────┘   │   │
│  └─────────────────────────────────────────────────────────┘   │
│         ▲           ▲           ▲           ▲                  │
│         │           │           │           │                  │
│  ┌──────┴──┐ ┌───────┴──┐ ┌──────┴──┐ ┌─────┴────┐            │
│  │ Simulator│ │Biometric │ │ Debrief  │ │  LMS     │            │
│  │ (gRPC)   │ │ Gateway  │ │ System   │ │ (REST)   │            │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

---

*End of System Context Diagram Document*