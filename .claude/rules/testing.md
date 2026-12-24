# Org-Wide Testing Standard

## The 5 Layers

| Layer | What it checks | Speed | When it runs |
|---|---|---|---|
| **L0 — Static** | Lint, format, types, YAML schema — **incl. the `clean-code.md` deterministic floor** (complexity/length/naming/error-handling rules, not just formatting) | < 1 min | Every push, every branch |
| **L1 — Unit** | Pure logic, no external deps, mocks everything | < 5 min | Every push |
| **L2 — Integration** | Real DB, real queue, mocked HTTP | < 15 min | PR to `main` |
| **L3 — Contract** | API shape matches what consumers expect | < 5 min | PR to `main` |
| **L4 — E2E / Smoke** | Full happy path on real infra | < 10 min | PR to `main` |

## CI Gate Mapping

Two branches only (`dev` + `main`) — staging was removed with the staging environment.

```
dev push        →  L0 + L1                       (~5 min)
PR → main       →  L0 + L1 + L2 + L3 + L4        (blocking; this is the prod gate)
```

**Fail-fast rule:** L0 before L1 before L2. Never spin up a DB if linting fails.

**L5 — the QA gate (live dev acceptance), MANDATORY before prod promotion.** L0–L4 prove the code in
isolation/mocks; they do **not** catch integration/deploy/runtime/config bugs (e.g. the alembic
`fileConfig` that disabled all logging live, an unauthenticated API, an unlocked bound record). After a
service is live on **dev**, a **QA agent runs an adversarial test pass against the running service**, and
the prod-promotion PR is blocked until it's clean. Green CI is **not** sufficient to promote. See
`.claude/rules/qa-gate.md` (scope, severities, the fix→redeploy→re-verify-live loop).

## Testing taxonomy — the full functional / non-functional landscape, mapped onto our gates

Our spine is **L0–L5** (above) + **Game Days** (`reliability-and-gamedays.md`) + **eval**
(`agent-evaluation.md`). Every classic test type maps onto one of those — **don't invent a parallel
structure.** 🔴 required · 🟡 when it applies · scope-out = a deliberate, stated decision (need-first). Scale
by **path** (`bmad-compliance.md`) and **profile** (`workload-profiles.md`).

### Functional (what it does)
| Type | Home here | Required |
|---|---|---|
| Unit | **L1** | 🔴 every repo |
| Integration | **L2** (real DB/queue, testcontainers) | 🔴 Tier-A / Path-B+ |
| System | **L4** + the live **QA gate** | 🔴 before prod |
| Acceptance (UAT) | the live **QA gate** + synthetic-enterprise external-validation (port-on-need) | 🔴 Path-C |
| Smoke | **L4** | 🔴 every deploy |
| Sanity | a **targeted smoke of the changed surface** | 🔴 Path-A/E |
| **Regression** | CI **re-runs the full suite every PR** + the QA harness kept re-runnable each promotion | 🔴 always |
| API / Component | **L3 contract** (+ committed `openapi.yaml`) | 🔴 if it exposes/consumes an API |
| E2E | **L4** (Playwright for a UI) | 🔴 Path-B/C with a user journey |
| Database / Data-integrity | **L2** + `schema-erd` drift + the QA-gate data-integrity cases | 🔴 if it owns a schema |
| UI functional | Playwright | 🔴 if it has a UI |
| Monkey / Ad-hoc | the **QA-gate adversarial/exploratory pass** (that IS our ad-hoc layer) | 🔴 Path-B/C |
| **AI / RAG behaviour** | an **eval** (dataset + scorer/LLM-judge — `agent-evaluation.md`) | 🔴 🚀 if it calls an LLM |

### Non-functional (how well)
| Type | Home here | Required |
|---|---|---|
| Performance | `reliability-and-gamedays.md` (k6 baseline) | 🟡 latency/throughput-sensitive |
| Load | Game Day **02 (traffic ×10)** | 🟡 prod-grade |
| Stress | Game Day (breaking point + recovery) | 🟡 prod-grade |
| Spike / **Soak (endurance)** | Game Day spike; a long **soak runs on Contabo** (always-on) — the AKS lab is destroyed nightly, so soak can't run there | 🟡 need-first |
| Scalability | **HPA/KEDA** (`twelve-factor.md` #8) proven under Game-Day load; Azure Spot/on-demand pools | 🟡 autoscaling (🚀 startup) |
| Security | the **security review gate** (`bmad-compliance.md`) + **SAST** (CodeQL/semgrep) + **dep/secret scan** (trivy/gitleaks/dep-audit, `twelve-factor.md` #2); **DAST** need-first | 🔴 boundary/P0–P3 · 🟡 else |
| Usability / UX | `frontend-design` skill + the QA-gate UX lens | 🟡 if it has a UI |
| **Accessibility (WCAG / RGAA)** | an **automated `axe` gate in the E2E** (reference: retrieva) + `frontend-design` | 🔴 **if it has a UI** (cert BC02 / RGAA) |
| Reliability & Availability | `reliability-and-gamedays.md` SLO register + Game Days | 🔴 prod-grade |
| Recovery / DR | `reliability-and-gamedays.md` — **DR = the daily rebuild seam** (dump→destroy→restore, RTO/RPO) | 🔴 🏢 enterprise / stateful |
| Compliance / Regulatory | `bmad-compliance.md` regulatory layer (DORA/GDPR/AI-Act) + the obligations map | 🔴 🏢 enterprise (regulated) |
| Maintainability | `clean-code.md` floor + `code-review.md` + the rebuild test (`ai-native-engineering.md`) | 🔴 always |
| Portability | `twelve-factor.md` (#3 env-agnostic, #10 parity) — it **is** the lab thesis (same image → Contabo/AKS) | 🔴 always |

### Deliberate scope-outs (stated, not gaps — need-first, like the `project-governance.md` IS boundaries)
- **Compatibility matrix** (device/OS/legacy-browser) → **out**: browser-first, modern-evergreen only. Revisit if a real external-user surface demands it.
- **Heavy L10n/I18n testing** → beyond the docs' EN+FR i18n, **out** until a localized product exists.
- **Standalone pentest / dedicated fuzzing** → covered by the security gate + SAST/dep/secret scans + the QA-gate adversarial pass; a **real pentest is need-first** for a prod-PII / production-DORA claim.
Each is an **accepted risk with a revisit trigger**, not an oversight — say so to an auditor/interviewer.

### Per profile (`workload-profiles.md`)
🏢 **Enterprise (ktayl):** weights **security · compliance · reliability · DR** (regulated) + the full functional pyramid. 🚀 **Startup (retrieva):** weights **UI · accessibility · performance · the AI/RAG eval** + the functional critical-path; non-functional sized to the MVP (the scope-outs above apply harder).

## Language Matrix

| Stack | L0 | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|
| **Python (Frappe)** | ruff + mypy | pytest | bench run-tests + httpx | schemathesis | kubectl exec + httpx |
| **Python (scripts)** | ruff + mypy | pytest | pytest + testcontainers | — | manual |
| **Go** | golangci-lint | go test ./... | go test + testcontainers | openapi-validator | httpx / curl |
| **TypeScript** | eslint + tsc | vitest | vitest + MSW | — | Playwright |
| **YAML / Helm** | yamllint + kubeconform | helm lint | helm template + kube-score | — | ArgoCD diff |
| **HCL (OpenTofu)** | tofu fmt + validate | — | tofu plan (dry-run) | — | manual |
| **Ansible** | ansible-lint | molecule test | molecule converge | — | manual |

## Repo Classification

| Tier | Repos | Required layers |
|---|---|---|
| **A — Business logic** | `minicloud-erpnext`, `minicloud-plane`, `platform-demo` | L0 → L4 (full) |
| **B — Infrastructure code** | `minicloud-gitops`, `minicloud-opentofu`, `minicloud-ansible` | L0, L2 (plan/dry-run), L4 (ArgoCD diff) |
| **C — UI / docs** | `minicloud-backstage`, `ktayl-solution-web`, `minicloud-platform-docs` | L0, L1, L4 (Playwright) |
| **D — Tooling / ops** | `minicloud-ops`, `minicloud-open-webui`, `minicloud-onlyoffice` | L0, L1 |

### The tier's required layers are MANDATORY — "unit only" is the anti-pattern (2026-09-28)

**A Tier-A service is NOT Done, and MUST NOT be promoted to prod, with only L0+L1.** The by-far most common
failure observed (ktayl-underwriting was built with **L0+L1 only**, L1 heavily mocked) is skipping the
middle+top of the pyramid. Each skipped layer hides a distinct, real bug class — the QA gate then has to
catch live what a cheap pre-merge test should have:

| Layer | Catches (that unit-with-mocks CANNOT) | Real miss this session |
|---|---|---|
| **L2 Integration** (real DB/queue, testcontainers/compose) | actual schema/migrations/constraints/transactions/ORM behaviour | the alembic startup migration disabling all loggers; real Postgres semantics |
| **L3 Contract** (your API shape ↔ consumers; **your calls ↔ the collaborator's real contract**) | wire-format / schema drift at a service boundary | the **RFC3339 datetime** the app sent that policy-service rejected (`400`) — a contract test would have failed pre-merge |
| **L4 E2E / Smoke** (real happy path on real infra) | wiring/config/auth/deploy runtime bugs | unauthenticated API, live auth/JWKS/netpol, self-migration |

**Mock discipline (the core lesson).** A mock encodes an **assumption** about a collaborator. If the
assumption is wrong, the mocked unit test stays **green while prod fails** (exactly the RFC3339 and
logging bugs). Therefore: **every mocked boundary MUST be backed by an L3 contract test or an L2 real
integration that validates the assumption against the actual collaborator.** A boundary that is only ever
mocked is untested, not tested.

**Enforcement.** The tier's full layer set is part of the **Definition of Done** (a story is not Done on
unit alone — see `agile-execution.md`) and the **prod-promotion gate** (`gitops.md`): CI must actually run
L2/L3/L4 for Tier-A repos, and the live **QA gate** (`qa-gate.md`) is the backstop, not the substitute.
When building a Tier-A story, generate the **required layers**, not just unit tests. Reference backfill:
ktayl-underwriting (L2 integration + L3 contract against the policy-service OpenAPI + L4 smoke).

## Mandatory Conventions

### Directory layout (every repo)

```
tests/
  unit/         # L1 — pure logic, no external deps
  integration/  # L2 — real DB / queue
  e2e/          # L4 — smoke against real cluster
  fixtures/     # shared test data and factory functions
```

### Rules

1. **`make test`** runs L1 locally — no Docker, no network, < 5 min
2. **`make test-integration`** runs L2 with Docker Compose
3. **Coverage threshold: 70%** on business logic files (excludes hooks, `__init__.py`, scripts)
4. Every new public function or API endpoint → at least one happy-path + one failure test
5. No `# noqa` / `// nolint` without an inline comment explaining the exception
6. Test file names mirror the module: `dsn_generator.py` → `test_dsn_generator.py`
7. Fixtures live in `tests/fixtures/` — never inline large data blobs in test functions

> **HOW to set it up → the `test-pyramid-setup` skill** (the directory layout, make targets, the L2
> real-Postgres service-container pattern, the per-language L0–L4 matrix, the L3 contract-test recipe, and
> the Tier-A reference pattern from `minicloud-erpnext`). Pulled on demand when wiring a repo's tests.
> The live **QA gate** (L5) is the separate pre-prod backstop → `qa-gate.md` + the `prod-promotion-qa-gate` skill.
