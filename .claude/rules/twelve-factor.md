# Twelve-Factor — the app/process contract (Azure lab edition)

[12factor.net](https://12factor.net) is the baseline for every **custom-built service** on the lab —
**both** workload profiles (`workload-profiles.md`): enterprise `ktayl-core`/`ktayl-*` and startup
`retrieva`. The platform gives us most factors (ArgoCD + ESO/Key Vault + Workload Identity + managed data);
a few are **app-behaviour** the author must get right. This states each factor **as it applies on Azure**.

**Scope.** 12-factor governs the **stateless app/process layer**. Stateful backing services (Postgres,
Qdrant, vendor charts) are **attached resources**, legitimately exempt from the stateless purism of #6/#8/#9.

## The twelve, mapped to the Azure lab

| # | Factor | The standard here | Enforced by |
|---|---|---|---|
| 1 | **Codebase** | one repo per app, **trunk-based `main`**, many deploys from one artifact. App source lives in the product repo (`retrieva-app`, `ktayl-core`); this repo holds deploy config only (ADR-0005). | branch strategy, deployment-vs-code (`conventions.md`) |
| 2 | **Dependencies** | declare + **pin/lock** everything (`go.mod`/`pyproject`/lockfiles/`Chart.lock`); isolate in the image. Pin CI tools (no `@latest`); Renovate bumps via PR. **Dependency integrity (AI-era, mandatory):** every new dep must be **real + maintained + licence-compatible** — AI invents packages (*slopsquatting*), so verify it exists on the registry and isn't a typo-squat before adding it; run a **vuln + licence scan in CI** (`pip-audit` / `npm audit` / `govulncheck` / `trivy fs` + a licence check) as an L0/L2 gate. | lockfiles committed; CI dep-audit; review hunt (`code-review.md`) |
| 3 | **Config** | config in the **environment**; secrets via **ESO→Key Vault** or **Workload Identity**, **never in git** (blocked by `guard-write.py`); images **env-agnostic** (read at runtime — the per-env OIDC issuer; `window.__ENV__` for the retrieva Next frontend). | ESO/Key Vault (`cloud-ops.md`), `guard-write` hook. ✅ **strength** |
| 4 | **Backing services** | Postgres / Qdrant / Redis / Blob reached by a **URL/host in env** — swappable without code change. Enterprise: CNPG-on-AKS or **Azure Postgres Flexible Server**; startup: Postgres + **Qdrant** for vectors. | runtime host config |
| 5 | **Build, release, run** | CI builds an **immutable SHA image → ACR** (build) → a **Git change** sets the tag (release) → **ArgoCD** syncs it (run). Immutable + versioned; **never edit a running release's tag by hand**. Promotion = Argo-on-apply (no Kargo on the lab). | CI + ArgoCD + CODEOWNERS |
| 6 | **Processes** | **stateless, share-nothing**; ALL state in backing services. **No in-process session/cache/lock that breaks multi-replica** — use Postgres/Redis. (The ephemeral lab *destroys the cluster nightly* → a process holding state is doubly wrong.) | review — author-owned |
| 7 | **Port binding** | self-contained (ships its own server), exports **one port**, exposed via a Service + **Traefik Gateway API** Ingress. | ingress (`cloud-ops.md`) |
| 8 | **Concurrency** | **scale horizontally** (replicas). Startup: **HPA/KEDA** autoscale is a first-class goal (retrieva). Enterprise: prod HA 2–3 replicas; KEDA-on-queue-lag need-first. | HPA/KEDA |
| 9 | **Disposability** | **fast startup**, **graceful SIGTERM** (drain, close DB), **robust to sudden death** (idempotent work). **Doubly important on an ephemeral lab** — a cluster is *expected* to vanish; the daily data dump/restore seam (`cloud-ops.md`) is the backing-service side of this. | review — author-owned |
| 10 | **Dev/prod parity** | the **SAME artifact** runs dev + prod (never rebuilt per-env); same backing-service type + major version; **real DB in L2 tests**. On the lab dev+prod are two namespaces/overlays from `main`. | same-image deploys; testcontainers |
| 11 | **Logs** | emit to **stdout** as an event stream → Promtail/OTel → **Loki** (self-hosted — Azure Container Insights is **OFF** for cost, ADR-0004). Never manage log files; **never disable your own loggers**. | self-hosted obs. ✅ |
| 12 | **Admin processes** | one-off tasks (seeds, migrations, RAG re-index) run as **Jobs/CronJobs** in the **same image + env**. Schema migrations = the documented exception (self-migrate on boot or a same-image initContainer). | CronJobs/Jobs |

## The three the author must actively get right (the rest are platform-given)
- **#6 stateless** — no in-memory session/cache/lock on a multi-replica service (→ Postgres/Redis). The
  nightly-destroy lab makes any hidden process state fail loudly.
- **#9 disposability** — SIGTERM + drain; idempotent consumers; light startup (bootstrap eats into the 8h).
- **#12 admin processes** — migrations/seeds/re-index as Jobs, not woven into request handling.

## Per-profile note (`workload-profiles.md`)
Both profiles must satisfy all twelve — it's the *cloud-native* contract, and **startup is the more
cloud-native of the two** (retrieva leans hardest on #8 autoscale + #9 disposability). The enterprise
monolith (`ktayl-core`) is still a 12-factor *process* even though it's one deployable — modular-monolith ≠
stateful; it's a stateless app with internal module boundaries.

## Don't
- Don't bake env into an image or read it only at build time (#3) — breaks dev/prod parity + per-env OIDC.
- Don't put session/cache state in process memory on a multi-replica or nightly-destroyed service (#6/#9).
- Don't hand-edit a running release's ACR tag (#5) — change it in Git, let Argo sync.
- Don't manage log files or silence loggers in-app (#11); don't enable paid Azure log add-ons (ADR-0004).

Related: `cloud-ops.md` (ACR/ESO/Key Vault/Workload Identity/Argo), `conventions.md` (config, deploy-repo),
`schema-erd.md` (data layer + migrations), `reliability-and-gamedays.md` (#9 under failure),
`testing.md`/`qa-gate.md` (#10/#11 proof), `llmops.md`, `workload-profiles.md`.
