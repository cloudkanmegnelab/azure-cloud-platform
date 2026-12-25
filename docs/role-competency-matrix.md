---
sidebar_position: 9
---

# Role Competency Matrix

Proves the [learning roadmap](./learning-roadmap.md) covers every targeted role with ≥2 substantive
sessions in Month 1. The north-star is one identity - *Software Engineer - Cloud & AI Platform
Engineering / Distributed Systems* - these are its facets.

| Role | Month-1 sessions | Count | Evidence built |
|---|---|---|---|
| **SWE** - Software Engineer | S7, S9, S12 (+ ongoing module work) | 3+ | ktayl-core modules, retrieva app, Python AI copilot; polyglot services (Go/C#) in M3 |
| **PE** - Platform Engineer | S2, S3, S4, S5, S6, S8, S12 | 7 | reproducible AKS via Terraform modules, GitOps IDP (Argo/Traefik/ESO/Kyverno), golden paths |
| **DO** - DevOps | S1, S2, S5, S6, S9, S10 | 6 | OIDC zero-secret CI, build→ACR→cosign/SBOM→Trivy→deploy, progressive delivery, cost automation |
| **SRE** - Site Reliability | S4, S6, S8, S10, S11 | 5 | day-2 ops runbook, SLOs, chaos + rollback drills, DR across clusters, capacity |
| **CSA** - Cloud Solution Architect | S1, S2, S3, S7, S8, S11 | 6 | landing-zone, IAM/Entra, networking, HA/DR, multi-cluster, FinOps (two-budget model) |
| **AIE** - AI Engineer / AI Platform | **S9 (RAG + LiteLLM), S12 (full AI platform)** | 2 | RAG path + LLM gateway, agents, Presidio, model serving, AI observability (Langfuse) |

**Notes**
- AIE is 2 sessions but both are *substantive*: S9 stands up a RAG path + a LiteLLM gateway as a
  reusable platform service; S12 is the full AI platform (copilot, agents, evals, serving). M4+
  deepens it further.
- Every role has ≥2 dedicated sessions - no uncovered target.
- Later months (M2–M4+) add depth per role: SRE game-days, polyglot SWE carve-outs, AIE evals/serving.
