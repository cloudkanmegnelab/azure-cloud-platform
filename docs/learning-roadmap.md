---
sidebar_position: 8
---

# Learning Roadmap — 12 lab-days/month, 8h each

> Cadence = **12 lab-days/month, one 8h session/day (~96h), ongoing**. The S1–S12 table is
> **Month 1** (6 phases × 2 sessions). Each row's **Done=** is the bounded day goal; heavier items
> are **Stretch**. Later months reuse the same ephemeral platform and deepen (trajectory below).
> Role codes + coverage proof: [role-competency-matrix.md](./role-competency-matrix.md).

## Month 1 — foundational arc

| # | Session focus | Labs | Roles | Done = (deliverable) | Stretch |
|---|---|---|---|---|---|
| **P1 — Azure Foundation & IaC** |
| S1 | Landing-zone foundation | remote tfstate (Blob), RG/VNet/subnets/NSG, DNS zone, budgets 20/25/30 + token RG | CSA, DO | `terraform/foundation` applied once (**no cluster**) | NSG rule review (flow-log analytics OFF — needs Log Analytics) |
| S2 | Identity & zero-secret CI | ACR, Key Vault, Entra group, **GitHub-Actions OIDC federation** | CSA, DO, PE | green `terraform-plan` CI via OIDC | ACR tasks/retention |
| **P2 — AKS Core & cluster admin** |
| S3 | Ephemeral AKS via module | CNI Overlay+Cilium, Entra RBAC, **per-cluster OIDC/fed-creds/AcrPull**, pools/taints/Spot, up/down | PE, CSA | `apply`/`destroy` reproducible; kubeconfig via Entra | secondary-cluster apply |
| S4 | Day-2 operations | upgrades, drain/cordon, scheduling, tolerations, PDB, quotas, troubleshoot CrashLoop/OOM/Pending | SRE, PE | cluster-admin runbook | node image upgrade |
| **P3 — Platform Engineering (IDP)** |
| S5 | GitOps core | Argo CD app-of-apps, Traefik Gateway API, cert-manager (**DNS-01 wildcard**), **ESO→Key Vault**, **external-dns** | PE, DO | platform bootstraps from Git; DNS+TLS live | — |
| S6 | Obs · policy · pipeline | Prometheus+Grafana, Kyverno, GH Actions build→ACR→cosign/SBOM→Trivy→deploy | DO, PE, SRE | signed pipeline + core dashboards | **Loki/Tempo/OTel tracing** |
| **P4 — Enterprise (ktayl + Entra)** |
| S7 | Deploy ktayl-core | **Entra ID OIDC** (settle identity seam), Workload Identity→Key Vault, Postgres in-cluster + **seed/restore** | SWE, CSA | enterprise app live w/ Entra SSO | Azure DB for PostgreSQL *variant* (cost note) |
| S8 | Enterprise hardening | multi-team RBAC, Cilium NetworkPolicies, quotas, Pod Security, audit | CSA, SRE, PE | multi-tenant hardened + threat model | App Gateway/AGIC *variant* (hourly cost) |
| **P5 — Startup (Retrieva, cloud-native + RAG)** |
| S9 | Retrieva + autoscale + AI | env-agnostic images, HPA/KEDA, Argo Rollouts canary, Redis, **RAG path + LiteLLM gateway** | SWE, DO, AIE | scalable startup app + RAG online | Qdrant tuning |
| S10 | Scaling & resilience | k6 load, Spot 0→N, chaos (pod/node kill), rollback drills | SRE, DO | resilience evidence + SLOs | Azure Managed Grafana *variant* |
| **P6 — Multi-cluster, SRE & AI** |
| S11 | Multi-cluster & DR | secondary AKS, Argo CD multi-cluster, workload migration, DR drill, version compare | CSA, SRE | distributed arch + DR runbook | Fleet Manager |
| S12 | AI Platform on AKS | **ktayl-ai-copilot (Python)**: LiteLLM, Qdrant+RAG, agents, Presidio, model serving | AIE, SWE, PE | copilot demo + AI obs (Langfuse-lite) | **Langfuse v3 (needs ClickHouse → offload/stretch)**, MLflow |

Each session ends with a committed artifact (runbook/ADR/dashboard/demo) = portfolio evidence.

## Multi-month trajectory (each month = 12 days)

- **M1** — S1–S12 (foundation → AKS → platform → enterprise → startup → multi-cluster/AI).
- **M2** — SRE + security depth (chaos game-days, SLO error budgets, Kyverno/OPA depth, Azure-DB
  migration) + **AZ-104** prep.
- **M3** — polyglot ktayl (**integration→Go**, then the **C# actuarial** carve-out, each with an
  ADR), multi-cluster depth + **CKA** prep.
- **M4+** — AI-platform depth (agents, evals, model serving) + **AZ-305** & **AZ-400** + **KCNA** +
  portfolio polish / mock interviews. (Aligns to the Dec 2026 → Oct 2027 target.)

**Certs:** AZ-104 → CKA → AZ-305, plus AZ-400 (DevOps) and KCNA (cloud-native). *"KCNA-AI" was a
placeholder and is not a real cert — revisit CNCF's newer platform/AI certifications as they stabilize.*

## Cadence realism

12×8h/month on top of the work-study contract + the InitIA lab is ambitious. The cost model holds
*because days can be skipped* — `scripts/cost-report.sh` tracks **sessions completed**, so the
roadmap slips **visibly**, not silently. Fewer, deeper days beat many shallow ones.
