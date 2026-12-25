# ADR 0002 - Three substrates + the identity split

**Status:** Accepted · **Date:** 2026-12-11 · **Owner:** @KanmegneTabouguie
**Supersedes context:** the single "two-substrate" note in `shared-infra`; extends it to three.

## Context

The `minicloud` homelab is decommissioned. Portfolio + learning now need both an **always-on
showcase** (clickable live links) and a **deep cloud-native lab** (to master Azure/K8s/platform
engineering) - with different economics and identity models.

## Decision

Run on **three layers**, each with a distinct role:

| Layer | Path | Role | Lifecycle | Identity |
|---|---|---|---|---|
| **Contabo VPS - showcase** | `shared-infra/` (Docker Compose) | always-on live portfolio apps | 24/7 | **Authentik** (self-hosted) |
| **Azure AKS - the lab** | `azure-cloud-platform/` | ephemeral mastery lab (12 days/mo) | `apply`→`destroy` daily → €0 | **Microsoft Entra ID** |
| **App source repos** | `retrieva-app/`, `ktayl-*` | code built + CI-imaged | independent | app reads OIDC issuer per-env |

**Identity split rule:** the *same* application points at a **different OIDC issuer per substrate** -
**Authentik** on Contabo, **Entra ID** on AKS. On AKS we additionally use **Workload Identity**
(federated, keyless) for pod→Key Vault / pod→ACR / pod→Azure DNS.

**Deployment-vs-code separation (inherited discipline):** `azure-cloud-platform` holds *deployment
config + GitOps + Entra wiring + the curriculum* only. Application source stays in its own repo and
is deployed here via CI images + GitOps.

## Consequences

- Two identity backends to maintain, but each fits its substrate (self-hosted vs cloud-native) and
  demonstrates both skills. The app must read its OIDC issuer at **runtime** (env-agnostic image) -
  this is the clean seam that makes the split free (see ADR for S7 enterprise wiring).
- Showcase stays cheap + always-up (Docker Compose on a VPS); the lab stays ≈€0 when idle.
- A capability built on Contabo (e.g. ktayl + Authentik) can be re-demonstrated on AKS with Entra -
  the *same codebase*, different config.

## Open item

- **ktayl Authentik→Entra mechanism** (runtime OIDC config vs Helm overlay) - settled at session S7.
