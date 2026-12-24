---
title: "Reproduction Playbook — build it from zero (for a company/startup)"
sidebar_position: 0
---

# Reproduction Playbook — an ephemeral AKS platform from zero

> **Goal:** hand this to yourself (or a client) and rebuild the whole thing on a fresh Azure
> subscription, end to end, without an agent. It's the *generic* version of what we actually did on
> 2026-12-12 (see the [session log](../sessions/2026-12-12-foundation.md)); concrete values from our
> lab are shown as examples. Every command here was run for real — the gotchas are the ones we hit
> live, not textbook ones.

**What you'll have at the end:** a GitOps deployment repo, a permanent near-free Azure foundation
(remote state · registry · Key Vault · DNS · zero-secret CI identity · budgets), and an **ephemeral
AKS cluster** you `apply` in the morning and `destroy` at night — €0 nodes when idle.

## 0. Decisions to make up-front (the *cadrage* — adapt per client)

| Decision | Our lab | For a real company |
|---|---|---|
| Subscription | 1 PAYG | often **one per environment** (dev/prod) or a management group |
| Region | `francecentral` | nearest to users / data-residency rule |
| Budget | infra 30 € + tokens 20 € | the client's real envelope; alerts ≠ enforcement |
| Registry | **ACR Basic** (~5 €) | ACR Standard/Premium (geo-replication, private link) |
| Domain | `azlab.kanmegne.com` (delegated subzone) | a subzone of the client's domain |
| Repo | 1 **public** repo | **private org** repo (mind the secrets caveat, §3) |
| Identity | Entra ID | Entra ID + **PIM / Conditional Access** |
| Node strategy | on-demand platform pool + **Spot** workloads | prod: on-demand + availability zones; Spot only for interruptible |

## Prerequisites
`az` (logged in: `az login`), `terraform >= 1.5`, `gh`, `kubectl`, and a domain you can edit DNS on.

---

## 1. The deployment repo (one repo)

One repo holds infra + GitOps config; **app source stays in its own repos**. For a lab, public is
fine (zero secrets in Git). For a company, a private org repo — **caveat:** on some GitHub plans org
Actions secrets/vars reach *public* repos only, so a private repo may need repo-level vars.

```bash
git init -b main && git add -A && git commit -m "chore: scaffold"
gh repo create <org>/<repo> --private --source=. --remote=origin --push   # or --public for a lab
```

## 2. Bootstrap — the remote-state backend (run ONCE, local state)

The chicken-and-egg: this creates the Storage Account that every *other* Terraform state lives in, so
it uses **local** state itself.

```bash
cd terraform/bootstrap
cat > terraform.tfvars <<EOF        # gitignored
subscription_id      = "<sub-guid>"
storage_account_name = "st<client>labstate"   # 3-24 lowercase alnum, GLOBALLY unique
EOF
az storage account check-name --name st<client>labstate --query nameAvailable   # confirm free
terraform init && terraform apply
```
> **Gotcha (provider v5):** use `storage_account_id` (not the deprecated `storage_account_name`) on
> `azurerm_storage_container`.

## 3. Foundation — the permanent base (own remote state)

```bash
cd ../foundation
cat > terraform.tfvars <<EOF
subscription_id = "<sub-guid>"
acr_name        = "acr<client>lab"      # globally unique
key_vault_name  = "kv-<client>-lab"     # globally unique, 3-24
dns_zone_name   = "azlab.<client-domain>"
EOF

# the azurerm backend uses AAD auth → your user needs the blob DATA-plane role (Owner is NOT enough):
SA_ID=$(az storage account show -g rg-platform-state -n st<client>labstate --query id -o tsv)
az role assignment create --role "Storage Blob Data Contributor" \
  --assignee-object-id "$(az ad signed-in-user show --query id -o tsv)" \
  --assignee-principal-type User --scope "$SA_ID"
sleep 45    # RBAC propagation

terraform init \
  -backend-config="resource_group_name=rg-platform-state" \
  -backend-config="storage_account_name=st<client>labstate" \
  -backend-config="container_name=tfstate" \
  -backend-config="key=foundation.tfstate" \
  -backend-config="use_azuread_auth=true"
terraform plan        # review
terraform apply
```
> **Gotchas we hit live:**
> - **AAD backend 403** → the blob data-plane role above (subscription Owner = control-plane only).
> - **Budget threshold must be a whole number** → use integer % (e.g. `67/83/100`, not `66.67`).
> - **Log Analytics / Container Insights / Defender** are deliberately **OFF** — ingestion silently
> eats the budget.

## 4. Wire CI (OIDC) + delegate DNS

```bash
# zero-secret CI: publish the OIDC app's ids as repo VARIABLES (not secrets)
gh variable set AZURE_CLIENT_ID       -R <org>/<repo> -b "$(terraform output -raw github_oidc_client_id)"
gh variable set AZURE_TENANT_ID       -R <org>/<repo> -b "$(terraform output -raw tenant_id)"
gh variable set AZURE_SUBSCRIPTION_ID -R <org>/<repo> -b "<sub-guid>"
gh variable set TFSTATE_RESOURCE_GROUP  -R <org>/<repo> -b "rg-platform-state"
gh variable set TFSTATE_STORAGE_ACCOUNT -R <org>/<repo> -b "st<client>labstate"

# cluster-admin is group-based (local accounts are off):
az ad group member add --group lab-admins --member-id "$(az ad signed-in-user show --query id -o tsv)"

# DELEGATE DNS: read THIS zone's NS set (it's per-zone!) and add them at the parent domain:
az network dns zone show -g rg-platform-foundation -n azlab.<client-domain> --query nameServers -o tsv
# → add those 4 as NS records named `azlab` in the parent zone (Cloudflare/registrar, DNS-only)
dig NS azlab.<client-domain> +short     # verify it returns the Azure NS
```
> **Gotcha we hit live:** the Azure zone **name must equal** the delegated subdomain, and each zone
> gets its **own** NS set — if you recreate/rename the zone, the NS set changes and you must update
> the parent records (we moved `devandre.sbs`→`kanmegne.com` and the set went `ns*-09`→`ns*-07`).

## 5. The ephemeral cluster (the daily loop)

```bash
./scripts/up.sh primary briques     # apply: Free tier, CNI Overlay+Cilium, Entra RBAC, on-demand
                                     #        platform pool (+ Spot workload pool for plateforme/ai)
az aks get-credentials -g rg-aks-lab-primary -n aks-lab-primary --overwrite-existing
kubectl get nodes
az aks show -g rg-aks-lab-primary -n aks-lab-primary --query sku   # confirm classic (Base) + Free
./scripts/down.sh primary           # dump data → destroy → €0 nodes
./scripts/check-orphans.sh          # nothing left behind
```
CI equivalents: the `lab-up`/`lab-down` workflows (dispatch) and **`nightly-destroy`** (cron) do the
same via OIDC. `terraform-plan` gates every PR with fmt+validate.

## 6. Platform + workloads (S5–S9 — same pattern)

Argo CD app-of-apps installs the platform (Traefik/cert-manager/ESO→Key Vault/Kyverno/Prometheus/
Grafana/external-dns), then the workloads. Each new cluster re-syncs from Git each morning; the
daily-rebuild seams (external-dns, wildcard cert restored from Key Vault before cert-manager, data
seed/restore) make ephemeral feel permanent. (Built per the [roadmap](../learning-roadmap.md).)

---

## What changes for a REAL company (not a throwaway lab)

This is the interview-grade part — *what you'd do differently in production*:

- **Scope down the CI identity.** We gave the CI SP `Contributor` + `User Access Administrator` at
  subscription scope (fine for a solo lab). In prod: **custom roles**, RG-scoped, + **PIM** for
  just-in-time elevation; separate SPs per environment.
- **Separate subscriptions / management groups** per env (dev/prod), with **Azure Policy** guardrails.
- **Standard control-plane tier** where you need the API SLA; **availability zones** + PDBs + proper
  replicas for real HA (Free tier + Spot is a *lab* choice).
- **Managed data** (Azure Database for PostgreSQL, etc.) instead of in-cluster DBs; real **backups**
  + tested restore, not just a nightly dump.
- **Secrets**: keep the zero-secret posture (OIDC + Workload Identity + Key Vault) — it scales up
  cleanly; add rotation + Private Link on Key Vault/ACR.
- **Observability**: self-host is fine, but a company often wants **Azure Monitor managed
  Prometheus/Grafana** or Datadog — budget the ingestion.
- **Networking**: private cluster (no public API), Private Link, egress firewall/UDR, WAF on ingress.
- **DR / multi-region**: the secondary-cluster pattern (roadmap S11) becomes a real cross-region story.
- **The ephemeral model** stays valid for **non-prod** (dev/review environments destroyed nightly) —
  prod obviously runs 24/7. The FinOps win is biggest on the dev/CI side.

## Consolidated gotchas catalog (hit live — don't relearn them)
1. AAD backend auth needs *Storage Blob Data Contributor* (control-plane ≠ data-plane).
2. Budget notification `threshold` must be a whole number.
3. `azurerm_storage_container` → `storage_account_id`, not `storage_account_name` (v5).
4. The Azure DNS zone **name must match** the delegated subdomain; NS sets are **per-zone**.
5. Keep Log Analytics / Container Insights / Defender **off** unless budgeted.
6. Workload-identity federated-credential `subject` must exactly match
   `system:serviceaccount:<ns>:<sa>`; a new cluster = a new OIDC issuer (recreate per apply).
7. Spot pools: AKS auto-adds the `scalesetpriority=spot:NoSchedule` taint → workloads must tolerate it.
8. GitHub Actions on deprecated Node 20 → bump action versions when convenient.

## Verification checklist
- [ ] `rg-platform-state` + `rg-platform-foundation` + `rg-ai-tokens` exist; **no cluster** → €0 nodes.
- [ ] `gh variable list` shows the 5 `AZURE_*`/`TFSTATE_*` vars.
- [ ] `dig NS azlab.<client-domain>` returns the Azure NS.
- [ ] `terraform-plan` CI is green on a PR.
- [ ] `up.sh` → `kubectl get nodes` (Entra login) → `az aks show … sku` = Base/Free → `down.sh` → `check-orphans` clean.
- [ ] Budgets exist (infra + tokens); Container Insights/Defender confirmed OFF.
