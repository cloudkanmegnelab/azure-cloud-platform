# ADR 0004 - Cost & budget model (the honest recount)

**Status:** Accepted · **Date:** 2026-12-11 · **Owner:** @KanmegneTabouguie

## Context

The whole lab's reason to exist is cloud mastery *without* a permanent bill. Earlier estimates were
optimistic - they used Spot-only prices, an 8h (not 9h) window, and **omitted managed OS disks, the
load balancer and the public IP**. Counted honestly, the naive design is **over** the cap. This ADR
sets the real numbers and the levers that keep it under budget.

## Decision - two separate budgets

- **Azure infra budget: ≤ 30 €/month** - Azure Budget with alerts at **20 / 25 / 30 €**.
- **AI tokens budget: ≤ 20 €/month** - a separate Azure Budget on an **Azure OpenAI resource in its
  OWN resource group**, so tokens and infra never cross-contaminate.
- Alerts **warn, they do not stop spend.** The real guard is **`down.sh` + `nightly-destroy@21h` +
  `check-orphans.sh`** (ephemeral-by-default).

## The honest per-session recount (9h window, Spot workloads)

| Item | Cost/session |
|---|---|
| Platform pool 2× D2as_v5 (on-demand, 9h) | ~1.7 € |
| Spot workload pool (0→3, bursty) | ~0.3–0.6 € |
| **Load balancer + public IP + managed OS disks** | ~0.5–0.8 € |
| **Per session total** | **~2.6–3 €** |

**Monthly:** ~2.6–3 € × 12 + ACR Basic ~5 € ≈ **~36–41 € - OVER the 30 € cap** if left as-is.

## Levers that bring it back under 30 €

1. **`os_disk_size_gb` = 30–64 GB Standard SSD on *every* pool** (AKS defaults to 128 GB Premium).
   Ephemeral OS disk is **not** available on D2as_v5 (no temp disk), so Standard SSD is the lever.
2. **S1–S2 run NO cluster** (foundation + CI only) → the `briques`/cluster profiles are used only
   from **S3**, cutting ~2 of the 12 cluster-days.
3. If still tight: swap the 2× D2as_v5 platform pool for **1× `B4as_v2`** (cheaper per vCPU), or run
   **1 on-demand platform node + less-critical platform pods on Spot**.
4. **Observability lean-by-default** (Prometheus + Grafana); Loki/Tempo only on dedicated days.
5. **Managed services are variant-only** (App Gateway, Managed Grafana, Azure Monitor, Azure DB bill
   by the hour) - stood up in specific sessions to learn + compare cost, then torn down.
6. **Secondary cluster adds ~1.5 €/day** → used sparingly (multi-cluster/DR days).

With levers 1–2 applied, a typical 12-day month lands **under 30 € infra**; the cost-report surfaces
the real figure each run.

## Permanent (idle) cost

Mostly **ACR Basic ~5 €/mo** + negligible state storage / Key Vault operations / DNS zone. The LB,
public IP and disks are **per-cluster → ephemeral**, not permanent.

## Azure always-free tier - what we lean on (and its limits)

The design already sits mostly on **always-free** services. The free tier makes everything *around*
the cluster free, but **AKS nodes (VMs) are never free** - Azure's own wording: *"cluster management
is free; you'll incur a charge for resources consumed by nodes."* So the free tier changes the
**permanent floor**, not the per-session node cost.

| Our resource | Free? | Note / monthly limit |
|---|---|---|
| AKS control plane (Free tier) | ✓ always free | nodes are charged separately |
| Virtual Network / subnet / NSG | ✓ always free | 50 VNets |
| Microsoft Entra ID (OIDC, groups, Workload Identity) | ✓ always free | 50,000 objects + SSO |
| Azure Policy · Cost Management | ✓ free | - |
| Azure Monitor (basic) | ✓ free allowance | we self-host Prom/Grafana; **Log Analytics stays OFF** (ingestion bills) |
| Outbound bandwidth | ✓ **100 GB/mo** free | a lab stays well under - watch repeated large image pulls |
| **Node VMs (D2as_v5 ×N)** | ✗ **never free** | the real per-session cost (~2–3 €); Spot cuts it |
| **ACR Basic** | ✗ no free tier | ~5 €/mo - **the only always-on paid piece** (see lever below) |
| Standard LB + public IP + managed OS disks | ✗ | per-session (ephemeral) ~0.5–0.8 € |
| Azure DNS zone | ✗ | ~0.50 €/mo permanent |
| Key Vault / Storage (tfstate) | ~free | per-operation / pennies |

**Lever to ~€0 idle:** the permanent floor is ~90 % ACR → swapping **ACR → ghcr.io** (free) drops it
to **~€0.50/mo** (just the DNS zone). Nodes stay paid regardless (no free tier makes real VMs free).

**Free services for future *variant* sessions** (demo managed services without breaking budget - each
has a monthly cap; crossing it bills):
- **Azure SQL Database** serverless - up to 10 DBs / 100k vCore-sec / 32 GB **always free** (managed
  relational - note: SQL Server, not Postgres; ktayl uses Postgres in-cluster).
- **Cosmos DB** - 1000 RU/s + 25 GB free (NoSQL) · **Static Web Apps** - free frontend hosting.
- **Functions** - 1M req/mo · **Container Apps** - 180k vCPU-s/mo · **API Management** - 1M calls/mo ·
  **Event Grid** - 100k ops/mo (all free, separate compute planes from AKS).

**Discipline:** "always free" ≠ unlimited - each carries a **monthly quota** that is the *design
constraint* to stay inside; the budget (20/25/30) + `cost-report` are only the backstop.

## Reporting

`scripts/cost-report.sh` summarizes month-to-date spend **and sessions completed**, so if the
cadence slips the roadmap slips **visibly**, not silently (the budget then simply underspends).
