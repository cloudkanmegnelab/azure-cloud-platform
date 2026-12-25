# ADR 0003 - Hybrid AKS architecture (foundation + ephemeral clusters)

**Status:** Accepted · **Date:** 2026-12-11 · **Owner:** @KanmegneTabouguie

## Context

The lab must behave like a small enterprise AKS platform (enterprise + startup workloads,
multi-cluster) yet cost ≈€0 when idle and rebuild cleanly every morning. A single always-on cluster
(the earlier 4× D2as_v5 proposal) breaks the budget; a naive "destroy everything" breaks state,
identity, DNS, TLS and data.

## Decision

### Permanent foundation - own tfstate, survives every destroy
RG, VNet/subnets/NSG, **ACR Basic**, **Key Vault**, **Azure DNS zone**, Entra group `lab-admins`,
and the **GitHub-Actions OIDC federation ONLY** (stable, repo-scoped). Remote tfstate in an Azure
**Blob** container (bootstrapped once via `terraform/bootstrap`).
**Explicitly OFF:** Container Insights, Log Analytics workspace, Microsoft Defender for Containers -
log-ingestion billing silently eats the budget. Observability is **in-cluster**.

### Ephemeral clusters - own tfstate each, destroyed daily
- **primary** (default): Free control-plane tier, **Azure CNI Overlay + Cilium**, Entra RBAC
  (`local_account_disabled = true`), OIDC issuer + Workload Identity. Two pools:
  - **platform pool - on-demand (non-Spot), 2× `Standard_D2as_v5`** (4 vCPU / 16 GB): hosts Argo CD,
    Traefik, cert-manager, ESO, Kyverno, Prometheus, Grafana. Stability floor + cost driver. *A single
    B2s (~1.9 vCPU / ~2.3 GB) cannot host this → rejected.*
  - **workload pool - Spot, `Standard_D2as_v5` autoscale 0→3**: AKS auto-taints
    `kubernetes.azure.com/scalesetpriority=spot:NoSchedule`; workloads **tolerate that key** (not a
    custom one). **Spot=0:** a **separate capped on-demand fallback pool (min 0 / max 1)** absorbs
    workloads, cluster-autoscaler **priority expander** prefers Spot so the fallback is last-resort.
  - **All pools:** `os_disk_size_gb` 30–64, **Standard SSD** (ephemeral OS disk is not available on
    D2as_v5 - no temp disk). See ADR-0004 for the cost reason.
- **secondary** (multi-cluster/DR days only): Free tier, 2× small on-demand, no workloads.

### Per-cluster identity wiring - recreated on EVERY `apply`, in `modules/identity`
Each `apply` mints a **new OIDC issuer URL**, so none of this can live in foundation:
- the cluster **OIDC issuer** + Workload Identity;
- **federated credentials** for the k8s service accounts of **ESO→Key Vault**, **app→Key Vault**,
  **cert-manager→Azure DNS**, **external-dns→Azure DNS** (the DNS two also get a **DNS Zone
  Contributor** role on the zone);
- the **AcrPull** role assignment (kubelet/managed identity → ACR).
> Omitting cert-manager/external-dns here, or hoisting any of it into foundation, breaks DNS + TLS
> (S5) and app SSO (S7) every morning.

### Platform layer - Argo CD app-of-apps
Traefik (Gateway API), cert-manager, External Secrets → Azure Key Vault, Kyverno, **Prometheus +
Grafana by default**. **Loki + Tempo + full tracing = stretch** (added on dedicated days, not every
bootstrap - they would otherwise need a 3rd platform node and blow the budget). Optional Backstage.

### Daily-rebuild realities
- **DNS:** public IP changes every `apply` → **external-dns** reconciles into the permanent Azure
  DNS zone each morning.
- **TLS:** daily LE re-issue hits the duplicate-cert rate limit → a **DNS-01 wildcard cert**
  (`*.lab.<domain>`) issued once, stored in Key Vault; each morning **ESO restores the wildcard
  secret (+ PushSecret) BEFORE cert-manager starts**, so cert-manager finds a valid cert and does
  not re-issue; LE **staging** issuer for throwaway testing.
- **Data:** Postgres/Qdrant wiped nightly → `scripts/seed-restore.sh`; the **dump runs inside BOTH
  `down.sh` AND `nightly-destroy`, BEFORE the destroy**, into its **own Blob container** (separate
  from tfstate). Restore at bootstrap.
- **Bootstrap time:** ~20–30 min/morning (apply + Argo sync) **counts against the 8h**.

### Sizing profiles (Terraform) - orthogonal to enterprise/startup (workload)
`briques` (platform pool only; S3–S6) · `plateforme` (platform + Spot workload pool; S7–S11) ·
`ai` (platform + larger Spot pool for AI; S12).

## Consequences

Reproducible, near-production AKS that costs ≈€0 when idle; identity/DNS/TLS/data all survive the
daily rebuild; the budget is defensible (ADR-0004). The `--admin`-free, Entra-RBAC-only posture mirrors
real enterprise AKS. Trade-off: ~20–30 min/day of rebuild overhead - accepted, and partly the point
(you practice the bootstrap every day).
