# Cloud Ops — the LIVE infra (Azure ephemeral AKS lab)

The operational twin of the dead minicloud `connectivity.md` / `urls.md` / `ops-runbooks.md`. **This is
the only live substrate reachable from an agent session** (plus Contabo for the showcase). There is **no
controller, no `ssh controller`, no `kubectl --context minicloud`, no `10.0.0.200`, no Harbor** — those
belong to hardware that no longer exists. Deep detail lives in `docs/runbooks/` and the ADRs; this is the
quick operational map.

## The three substrates (ADR-0002)

| | Contabo VPS — showcase | **Azure AKS — this lab** | App source repos |
|---|---|---|---|
| Path | `shared-infra/` (Docker Compose) | `azure-cloud-platform/` | `retrieva-app`, `ktayl-core`, `ktayl-*` |
| Lifecycle | 24/7 | `up.sh` ~08:00 → `down.sh` ~17:00 → **€0** | independent repos |
| Identity | **Authentik** | **Microsoft Entra ID** (Workload Identity, OIDC) | same env-agnostic image, OIDC issuer per-env |
| Registry | — | **ACR** (`az acr`) | CI publishes image; lab re-tags into ACR (ADR-0005) |

## The daily loop (PLAYBOOK.md)
```bash
./scripts/up.sh primary <profile>        # terraform apply the ephemeral cluster (~5-10 min)
az aks get-credentials ...               # Entra-gated kubeconfig (local accounts are OFF)
#   Argo CD app-of-apps syncs platform/ then workloads/ (DNS + TLS restored)  ~10-20 min
#   … the session's roadmap goal …
./scripts/down.sh primary                # dump data → terraform destroy (verifies layer=ephemeral) → €0
./scripts/check-orphans.sh               # disks / public IPs / MC_* RGs / Standard LB left behind
```
Profiles (`briques` / `plateforme` / `ai`) are a **Terraform sizing** concern, orthogonal to the
enterprise/startup **workload** profile.

## Access & identity
- **Subscription:** `az account show` must be the right one; `az login` fresh if stale.
- **kubectl is Entra-gated:** you must be in the Entra group **`lab-admins`** or every call is `Forbidden`
  (AKS local accounts are disabled by design). `az aks get-credentials -g <rg> -n <cluster>`.
- **Pods → Azure keyless** via **Workload Identity** (fed-cred per cluster, a *new OIDC issuer each apply*)
  → Key Vault & Azure DNS & AcrPull. Defined in `terraform/modules/identity`.
- **CI → Azure keyless** via **GitHub Actions OIDC federation** (`azure/login@v2`) — **no stored secret**.

## Secrets (replaces Vault/ESO-on-minicloud)
- Source of truth = **Azure Key Vault** (permanent foundation). In-cluster delivery = **External Secrets
  Operator → Key Vault** (`platform/external-secrets`). **No secret in Git** — OIDC for CI, Workload
  Identity for pods, Key Vault for the rest.
- The wildcard TLS cert is **restored from Key Vault before cert-manager starts** each morning (daily-
  rebuild seam, ADR-0003).

## DNS / TLS / ingress
- **Azure DNS zone `azlab.kanmegne.com`** (delegated, permanent). **external-dns** writes records into it
  each apply; **cert-manager** does DNS-01 wildcard. Ingress = **Traefik (Gateway API)** in `platform/ingress`.
- Docs site: **`docs.kanmegne.com`** (Docusaurus → GitHub Pages, custom domain — stable regardless of org).

## The permanent vs ephemeral split (NEVER cross it)
- **Permanent (own tfstate, survives every destroy):** `rg-platform-state`, `rg-platform-foundation`,
  `rg-ai-tokens` — ACR, Key Vault, DNS zone, Entra `lab-admins`, GitHub-OIDC federation, remote tfstate.
  **Foundation is sacred:** the session lifecycle never touches `rg-platform-*`; `down.sh` refuses any RG
  not tagged `layer=ephemeral`.
- **Ephemeral (destroyed daily):** the AKS clusters (`primary`, `secondary`) + their `MC_*` RGs.

## Cost (ADR-0004) — see `agent-finops.md`
Two separate budgets: **infra ≤30 €** (alerts 20/25/30) + **tokens ≤20 €** (own RG). **Container Insights
/ Log Analytics / Defender are OFF** on purpose. Spot workload pool + on-demand platform pool. The real
guard is **teardown + `nightly-destroy@21h` + `check-orphans`**, not the alert.

## Golden rules (PLAYBOOK.md)
1. **Destroy, don't stop.** A stopped cluster still bills disks + IPs.
2. **Portal = read-only.** Everything is created by Terraform; nothing by hand (or `destroy` leaks it).
3. **No secrets in Git.** OIDC / Workload Identity / Key Vault.
4. **Foundation is sacred.** Never `terraform destroy` or `az group delete` a `rg-platform-*`.
5. **Pace GitHub/git to human speed.** No bursts of push/PR/merge (anti-suspension — a burst got the
   owner's account suspended before).
6. **No `terraform apply` / spend without the owner.** Cost stays €0 until a session is chosen.

## Runbooks (the deep detail)
`docs/runbooks/one-time-setup.md` (bootstrap+foundation+OIDC+DNS, once) · `session-lifecycle.md` (the
day) · `troubleshooting.md` (symptom→fix) · `build-from-zero.md` (reproduce company-agnostic).
