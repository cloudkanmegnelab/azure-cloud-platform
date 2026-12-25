# ADR 0005 - Workload delivery & repo topology (lab org, no app forks)

**Status:** Accepted · **Date:** 2026-12-13 · **Owner:** @KanmegneTabouguie

## Context
We're about to deploy the workloads - **enterprise (ktayl)** and **startup (retrieva)** - onto the
lab. Their app repos already build and deploy to **Contabo** (Docker Compose, Authentik) with their
own CI. Running that same CI on the lab would (a) conflict with the existing prod pipeline, (b) need
**Azure-native** config (build→ACR, deploy to AKS, **Entra** identity), and (c) risk changing
production app repos while experimenting. We also do **not** want to maintain the same code in two
places.

## Decision
1. **App source = a single copy in the personal repos** (`KanmegneTabouguie/retrieva-app`,
   `ktayl-core`, …). **No forks, no copies** → no double-edit.
2. **The lab platform + deployment + CI/CD lives in `cloudkanmegnelab/azure-cloud-platform`** (this
   repo was moved into the new **`cloudkanmegnelab`** org).
3. **The only prod↔lab difference is the CI/CD pipeline + deploy target + identity config** (Entra on
   AKS vs Authentik on Contabo, via **runtime OIDC** on the same env-agnostic image) - **not the code.**
4. **Mechanism** (deployment-vs-code): the lab CI either
   - **pulls the env-agnostic image** the personal repo's CI already publishes and re-tags it into
     **ACR**, **or**
   - **checks out the personal repo source read-only** (`actions/checkout` `repository:` + a read
     token) and builds → **ACR**.
   Then **Argo/Helm in `workloads/`** deploys it to AKS with Entra config.
5. **Deployment config (Helm/Argo) stays in `azure-cloud-platform/workloads/`** - never in the app repo.

## Consequences
- **Zero code duplication**; production app repos stay untouched; the lab can break freely.
- Migration knock-ons handled: **OIDC federation** rebound to `cloudkanmegnelab/...`, **Pages**
  re-published, git remote + Docusaurus config updated.
- **Docs URL changed** → `https://cloudkanmegnelab.github.io/azure-cloud-platform/`. *(Option: point a
  custom domain `docs.kanmegne.com` via Cloudflare later - stable regardless of org/personal.)*
- **Trade-off:** you can't commit *lab-specific code changes* to a separate lab repo (that's the
  point). If a deep experiment ever needs to diverge the code, revisit with a true fork **then**.

## Alternatives considered
- **Fork apps into the lab org** - rejected: upstream coupling + still a second place to edit.
- **Independent copies of the apps** - rejected: double-edit, the thing we're avoiding.
- **Add a lab CI workflow inside the app repo** - rejected: pollutes the production repo with
  lab/Azure concerns.

## Related
[ADR-0002](./0002-three-substrates.md) (substrates + identity split) ·
[ADR-0003](./0003-hybrid-aks-architecture.md) · the
[build-from-zero playbook](../runbooks/build-from-zero.md) · `workloads/README.md`.
