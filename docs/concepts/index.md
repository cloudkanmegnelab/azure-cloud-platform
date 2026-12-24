---
title: Concepts (revision tracks)
sidebar_position: 0
slug: /concepts
---

# Concepts — revision tracks for the job

Each track explains the concepts **as this repo actually uses them**, tied to real files, with an
interview angle + exercises. A track is written **only once the repo has real code to tie it to** —
that's the learning contract (no generic textbook filler).

| Track | Status | Tied to |
|---|---|---|
| [Terraform](./terraform.md) · [exercises](./terraform-exercises.md) | ✓ ready | `terraform/{bootstrap,foundation,modules/aks,clusters/primary}` |
| [Landing zone](./landing-zone.md) | ✓ ready | `foundation` (the lab-scale landing zone — identity/network/security/governance as code) |
| [Azure identity](./azure-identity.md) | ✓ ready | `foundation` (GitHub OIDC, Entra, RBAC) + `modules/aks` (Workload Identity, AAD RBAC, AcrPull) |
| [AKS (cluster/infra)](./aks.md) | ✓ ready | `modules/aks` (node pools, Spot, CNI Overlay+Cilium, autoscaler) |
| [Networking](./networking.md) | ✓ ready | `foundation` (VNet/subnet/NSG) + `modules/aks` (CNI Overlay+Cilium, cidrs) |
| Kubernetes (workload layer) | ⏳ after **S7** | `workloads/` (Deployments/Services/Ingress/HPA/PDB — not built yet) |
| GitOps / Argo CD | ⏳ after **S5** | `platform/` + `gitops/` (app-of-apps — not built yet) |
| Observability (Prometheus/Grafana) | ⏳ after **S6** | `platform/observability/` |
| CI/CD (GitHub Actions + OIDC) | code shipped (step 4) — track doc next | `.github/workflows/` (terraform-plan · lab-up/down · nightly-destroy · cost-report) |

**How to revise:** pick a ✓ track → read a concept → open the cited file → do the exercise. When the
⏳ tracks' code lands (per the [roadmap](../learning-roadmap.md)), they get the same treatment.
