---
title: "Session 2026-12-12 - bootstrap + foundation applied"
sidebar_position: 1
---

# Session log - bootstrap + foundation (first real apply)

**Date:** 2026-12-12 · **Mode:** Guidé / pair · **Roadmap:** S1–S2 · **Result:** ✓ permanent base live.

This is the execution-as-teaching record for the first real `apply`. Reproduction steps are in
[one-time-setup](../runbooks/one-time-setup.md); this log captures *what actually happened* +
the gotchas we hit (the useful part).

## What was applied `[verified]`

**bootstrap** (local state) - 4 resources:
- `rg-platform-state`, storage account `stkanmegnelabstate`, containers `tfstate` + `cluster-data`.

**foundation** (remote state `foundation.tfstate`) - 18 resources:
- RG `rg-platform-foundation` + `vnet-lab` / `snet-aks-nodes` / `nsg-aks-nodes`
- **ACR** `acrkanmegnelab` (`acrkanmegnelab.azurecr.io`, Basic)
- **Key Vault** `kv-kanmegne-lab` (RBAC auth)
- **DNS zone** `azlab.kanmegne.com`
- Entra **group `lab-admins`** + the **GitHub OIDC** app/SP + 2 federated creds (main + PR)
- CI SP role assignments: **Contributor** + **User Access Administrator** (subscription scope)
- `rg-ai-tokens` + budgets (infra 30 € @ 67/83/100 % ≈ 20/25/30 · tokens 20 €)

**Key outputs (non-secret identifiers):**

| Output | Value |
|---|---|
| ACR login server | `acrkanmegnelab.azurecr.io` |
| Entra tenant id | `a194b1ec-…` |
| GitHub OIDC client id | `58184dc2-…` (there is **no client secret** - federation) |
| `lab-admins` group object id | `4389d60c-…` |

## Post-apply wiring `[verified]`
- GitHub repo variables set (`AZURE_CLIENT_ID`/`TENANT_ID`/`SUBSCRIPTION_ID` + `TFSTATE_RESOURCE_GROUP`/`TFSTATE_STORAGE_ACCOUNT`) → **cloud CI (lab-up/down, nightly-destroy, cost-report) is live.**
- Current user added to `lab-admins` (`member check: true`) → cluster-admin once a cluster exists.

## Gotchas hit + root cause + fix (the teaching)

1. **AAD backend auth needs a data-plane role.** `terraform init` of `foundation` against the
   `use_azuread_auth=true` azurerm backend would 403 - subscription **Owner** grants control-plane,
   **not** blob data-plane. **Fix:** assigned *Storage Blob Data Contributor* to the user on the
   state SA, waited ~45 s for RBAC propagation. `[verified]`
2. **Budget thresholds must be whole numbers.** `plan` errored `Attribute must be a whole number,
   got 66.67`. Azure consumption-budget notification `threshold` is an integer %. **Fix:** 67/83/100
   (≈ 20/25/30 € of a 30 € budget) instead of 66.67/83.33. `[verified]`
3. **`azurerm_storage_container.storage_account_name` is deprecated** (→ `storage_account_id`,
   removed in provider v5). **Fix:** switched both containers to `storage_account_id`. `[verified]`

## Remaining manual step (your action)
**Delegate DNS** - the zone was renamed `azlab.devandre.sbs` → `azlab.kanmegne.com` this session (we
moved to **kanmegne.com**), so it got a **new** Azure NS set. Add these NS records for `azlab` at the
`kanmegne.com` DNS (DNS-only / grey-cloud), so cert-manager DNS-01 + external-dns work at S5:
```
ns1-07.azure-dns.com.
ns2-07.azure-dns.net.
ns3-07.azure-dns.org.
ns4-07.azure-dns.info.
```
NS sets are **per-zone** - if the zone is ever recreated, re-read them:
`az network dns zone show -g rg-platform-foundation -n azlab.kanmegne.com --query nameServers -o tsv`.
Verify: `dig NS azlab.kanmegne.com +short` → returns the four `ns*-07.azure-dns.*`.

## Cost now `[verified]`
Permanent floor started (~5 €/mo - mostly ACR). **No cluster running → no node spend.**

## Next
**S3 - first ephemeral cluster:** `./scripts/up.sh primary briques` → `kubectl get nodes` +
`az aks show -g rg-aks-lab-primary -n aks-lab-primary --query sku` (confirm classic/Free) →
`./scripts/down.sh primary`. Then wire the platform layer (S5).
