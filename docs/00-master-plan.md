---
slug: /
title: Master Plan
sidebar_position: 1
---

# Azure Cloud Platform - Master Plan

> **Canonical overview** of the ephemeral AKS lab. Detail lives in sibling docs:
> [learning roadmap](./learning-roadmap.md) · [role matrix](./role-competency-matrix.md) ·
> ADRs [0001 cadrage](./adr/0001-cadrage-decisions.md) · [0002 three substrates](./adr/0002-three-substrates.md) ·
> [0003 hybrid AKS architecture](./adr/0003-hybrid-aks-architecture.md) · [0004 cost & budget](./adr/0004-cost-and-budget-model.md) · [0005 workload delivery & repo topology](./adr/0005-workload-delivery-and-repo-topology.md).
> Operator reference: [operator-notes](./operator-notes.md).

## Context

The former `minicloud` 6-node ThinkPad k3s homelab is **decommissioned**. Its `.claude/rules/*.md`
are kept only for their *portable engineering discipline* (GitOps, testing pyramid, BMAD,
docs-as-code, security) - not as live infra. Work now runs on **three layers** (ADR-0002), and this
repo is the **ephemeral Azure lab**: a managed AKS platform spun up for a work session and destroyed
at the end so infra costs ≈ €0 when idle.

**Cadence:** 12 lab-days per month - one **8h session/day (~96h/month), ongoing**. Destroy at the
end of each day. The structure is built once; mastery compounds monthly (see the roadmap).

## 1. The three layers

| | Contabo VPS - showcase | **Azure AKS - the lab (this repo)** | App source repos |
|---|---|---|---|
| Path | `shared-infra/` (Docker Compose) | `azure-cloud-platform/` | `retrieva-app/`, `ktayl-core/`, `ktayl-*`, `ktayl-ai-copilot/` |
| Role | Always-on **live portfolio links** | Ephemeral **mastery lab** | Code built + CI-imaged, deployed onto the lab |
| Lifecycle | 24/7 | `apply` ~08:00 → `destroy` ~17:00 (9h) → €0 | independent repos |
| Identity | **Authentik** (self-hosted) | **Microsoft Entra ID** (Workload Identity, OIDC) | app reads OIDC issuer per-env |
| Philosophy | self-hosted, pragmatic | Azure-native where free/cheap; self-host obs + ingress by default; managed = *variant* sessions | env-agnostic images |

**Identity split:** the *same* app points at a different OIDC issuer per substrate - Authentik on
Contabo, **Entra ID on AKS**. **Deployment-vs-code separation:** this repo holds deployment config +
GitOps + Entra wiring + the curriculum - never app source.

## 2. North-star + role targets

> **Software Engineer - Cloud & AI Platform Engineering / Distributed Systems.**

Six competency targets the lab must *provably* build - **SWE** (software), **PE** (platform),
**DO** (devops), **SRE** (reliability), **CSA** (cloud architect), **AIE** (AI platform). Coverage is
proven in [role-competency-matrix.md](./role-competency-matrix.md).

## 3. Architecture (summary - full detail in ADR-0003)

- **Permanent foundation** (own tfstate, survives every destroy): RG, VNet/subnets/NSG, **ACR Basic**,
  **Key Vault**, **Azure DNS zone**, Entra group `lab-admins`, **GitHub-Actions OIDC federation only**,
  remote tfstate (Blob). Container Insights / Log Analytics / Defender **explicitly OFF**.
- **Ephemeral clusters** (own tfstate each, destroyed daily): `primary` (CNI Overlay + Cilium, Entra
  RBAC, on-demand platform pool + Spot workload pool 0→3) and `secondary` (multi-cluster/DR days only).
- **Per-cluster identity** (recreated every `apply` - a new OIDC issuer each time): fed-creds for
  ESO/app/cert-manager/external-dns → Key Vault & Azure DNS, plus AcrPull. Lives in `modules/identity`.
- **Platform layer** (Argo CD app-of-apps): Traefik (Gateway API), cert-manager, ESO→Key Vault,
  Kyverno, Prometheus+Grafana (Loki/Tempo = stretch), external-dns, optional Backstage.
- **Cost:** two separate budgets - **infra ≤30 €** (alerts 20/25/30) + **tokens ≤20 €** (own RG). The
  honest recount (disks/LB/IP) and the mitigations that keep it under 30 € are in **ADR-0004**.
- **Daily-rebuild realities:** external-dns into the permanent DNS zone; DNS-01 wildcard cert restored
  from Key Vault before cert-manager starts; data seed/restore dumped *before* destroy into its own
  Blob container; ~20–30 min bootstrap counts against the 8h.

## 4. Workload landscape

- **Startup profile → `retrieva-app`** (+ backend) - cloud-native + RAG + LiteLLM gateway; HPA/KEDA,
  Argo Rollouts canary. The AI entry point.
- **Enterprise profile → ktayl (Entra ID)** - `ktayl-core` monolith first; services extracted only
  when a **forcing function** justifies it (different runtime/load/boundary/cadence/isolation/data
  ownership), each with an ADR - otherwise a ktayl-core module. Polyglot target: Go
  (`ktayl-integration`, `ktayl-mdm`), Python (`ktayl-ai-copilot`), C# (actuarial/IFRS-17,
  reinsurance). Built incrementally, not all at once.

## 5. Repo structure

```
terraform/   bootstrap · foundation(permanent) · modules · clusters/{primary,secondary}(ephemeral)
platform/    GitOps-managed: argocd · ingress(Traefik) · cert-manager · external-secrets · kyverno · observability · external-dns · backstage
workloads/   enterprise(ktayl/Entra) · startup(retrieva/RAG+LiteLLM)
gitops/      Argo CD Application/ApplicationSet + cluster registrations
.github/workflows/  oidc-login · terraform-plan · lab-up · lab-down · nightly-destroy · cost-report
scripts/     up · down · check-orphans · cost-report · bootstrap · validate · seed-restore
docs/        adr/ · runbooks/ · 00-master-plan · learning-roadmap · role-competency-matrix · diagrams/
```

## 6. Build order

1. **Docs** (this set). 2. **Skeleton + migration** (`terraform/cluster` → `clusters/primary`,
cluster-aware scripts). 3. **Terraform bootstrap + foundation + `modules/aks`**. 4. **CI** (OIDC,
terraform-plan, lab-up/down, nightly-destroy@21h, cost-report). 5. **Roadmap** session by session.

Built one step at a time; GitHub/git paced to human speed (anti-suspension). **No `terraform apply`
runs without the owner** - cost stays €0 until a session is chosen.
