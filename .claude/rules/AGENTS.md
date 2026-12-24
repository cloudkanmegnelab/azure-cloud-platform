# AGENTS.md — the engineering constitution for the Azure cloud lab

This is the tiny entry point an AI agent reads when working in `azure-cloud-platform`. The rules in
this directory are **auto-loaded**; this file just says what's here, what's **live** vs **portable
discipline**, and the two non-negotiables.

> **Context (ADR-0002 / `docs/00-master-plan.md`):** the former `minicloud` 6-node ThinkPad k3s homelab
> was **physically discarded and no longer exists** (electrical-safety hazard, 2026-11-28) — there is **no
> controller, no cluster, no `10.0.0.200`, no Harbor/Longhorn/Tailscale** to reach. Work now runs on three
> substrates — **Contabo** (always-on showcase, Authentik), **this Azure ephemeral AKS lab** (Entra ID),
> and the **app source repos**. This repo holds **deployment config + GitOps + the curriculum, never app
> source** (ADR-0005).

## The two non-negotiables (everything else scales by delivery path)

1. **Deployment-vs-code separation (ADR-0005 + `conventions.md`).** App source lives in its own repo
   (`retrieva-app`, `ktayl-core`, `ktayl-*`). This repo deploys it (Helm/Argo in `workloads/`, CI that
   re-tags to ACR). *If it would run in a container or be unit-tested, it's code → its own repo.*
2. **Cost stays €0 when idle — destroy, don't stop (ADR-0004 + `agent-finops.md`).** No `terraform apply`
   without the owner. The guard is `down.sh` + `nightly-destroy` + `check-orphans`, not the budget alert.

## What's in here

| File | What it governs | Live or portable? |
|---|---|---|
| **`cloud-ops.md`** | the Azure reality — `az`/AKS/ACR/Key Vault/Entra, the daily up→down loop, DNS/TLS, the permanent RGs | 🟢 **LIVE infra** |
| **`agent-engineering-principles.md`** | how I (the agent) must execute — think-first, simplicity, surgical, goal-driven | 🟢 behaviour |
| **`agent-finops.md`** | token + infra cost discipline; model routing; the two-budget model | 🟢 behaviour |
| **`reuse-first.md`** | adopt-Azure-native / reuse before build; the forcing-function service test | 🟢 behaviour |
| **`agent-evaluation.md`** | measure agent/LLM-product quality with Langfuse before shipping | 🟢 behaviour |
| **`codebase-exploration.md`** | map before you read; delegate fan-out to `Explore` (the Graphify token-saving twin of finops) | 🟢 behaviour |
| **`decision-records.md`** | no significant decision ships without explicit trade-offs + an ADR | 🟢 behaviour |
| `ai-native-engineering.md` | delegate production, never comprehension; the 3-phase human/AI split | 🔵 portable |
| `clean-code.md` · `code-review.md` · `testing.md` · `qa-gate.md` | the quality floor, the review lens, the test pyramid, the live L5 acceptance gate | 🔵 portable |
| **`pre-commit.md`** | the local, language-agnostic **commit** gate (`.pre-commit-config.yaml`) — runs the L0 floor at `git commit`, CI re-runs the same set | 🟢 behaviour |
| **`application-security.md`** | secure-by-design **build** standard — the 6 questions · input validation · authz-every-resource · rate-limiting · resilience · audit | 🟢 behaviour |
| `twelve-factor.md` | the stateless-app contract every custom service must satisfy | 🔵 portable |
| `bmad.md` · `bmad-compliance.md` · `agile-execution.md` | story-authoring + the **delivery paths A/B/C/E** that size everything + the Scrum execution loop | 🔵 portable |
| `architecture-strategy.md` · `tech-stack-selection.md` · `software-evaluation.md` | modular-monolith-first + forcing-function test · stack-per-workload · how to adopt a third-party tool | 🔵 portable |
| `documentation-standard.md` · `documentation.md` · `diagrams-as-code.md` · `schema-erd.md` | docs taxonomy + the docs-as-map discipline + C4-as-code + the auto-ERD | 🔵 portable |
| `project-governance.md` · `conventions.md` | RACI/roles/phases + the SA artefact set · deployment-vs-code + repo standardisation | 🔵 portable |
| `reliability-and-gamedays.md` · `evidence-and-proof.md` · `llmops.md` | SLOs/Game Days/postmortems · turn work into interview-grade proofs · per-product LLM observability | 🔵 portable |

**🔵 Portable caveat.** The portable rules were written for the minicloud platform, so their *examples*
may name dead infra (controller, `--context minicloud`, Harbor, Kargo, Longhorn, `10.0.0.200`). **The
principle transfers; the infra does not.** When an example conflicts with `cloud-ops.md`, `cloud-ops.md`
wins for anything operational. The legacy minicloud rules themselves live (bannered) in the
`cloudplateform` workspace root and `minicloud-gitops/` — not here.

## Port-on-need — minicloud rules NOT copied (pull + adapt when the work calls for it)
These are deliberately **not** always-loaded (they're either minicloud-coupled or only situationally
relevant — keeping them here would tax every session's context for nothing, against `agent-finops.md`).
When you start the matching work, copy the source from `../../minicloud-gitops/.claude/rules/<file>` and
**adapt** it (swap Vault→Key Vault, Longhorn→Azure disks, Kargo→Argo-on-apply, Authentik→Entra, etc.):

| When you're about to… | Port + adapt |
|---|---|
| adopt a cloud resource (need-first gate, the €-budget discipline) | `cloud-adoption.md` (adapt the 4-account model → your Azure budgets / ADR-0004) |
| choose how a Postgres runs (managed vs in-cluster), wire DB creds | `datastore-selection.md` · `db-credentials.md` (CNPG→AKS or Azure Flexible Server; Vault→Key Vault) |
| register every deployed system / capability | `capability-register.md` (point it at an azure-repo register, not the minicloud CSV) |
| build the synthetic-enterprise load or productize a brick | `synthetic-enterprise.md` · `productization.md` (career/evidence — mostly portable) |
| document the Platform↔IS / multi-level architecture | `platform-vs-information-system.md` · `architecture-views.md` (conceptual, portable) |
| build a browser-first BYOD workplace app | `workplace-architecture.md` (swap Authentik→Entra) |
| place workloads / avoid node-pin SPOFs | `scheduling.md` (Longhorn-specific → re-derive for AKS node pools/zones) |
| operate the GitHub product boards | `github-projects.md` (portable board model; the #numbers are minicloud's) |
| decide where a reusable script lives | `reusable-scripts.md` (homes differ → `scripts/` here) |
| document the agentic hooks | `agentic-guardrails.md` (the azure hooks already exist in `../hooks/`; this is the write-up) |

**Graphify + Caveman — where they live (the 12-skills mapping):** **Caveman** (reduce output tokens) =
`agent-finops.md` *LLM token discipline*; **Graphify** (cheap exploration / dependency mapping) =
`codebase-exploration.md` + the maps it points at (`diagrams-as-code.md`, `schema-erd.md`).

## Deterministic layer — `hooks/` + `settings.json` (4 hooks)
A rule makes a violation rare; a hook makes it impossible (the `agentic-guardrails` philosophy). The hooks
are **narrow, fail-open, first-token-dispatch** (false positives get hooks disabled). What they block:
- **`guard-bash.py`** (PreToolUse·Bash) — **destroy** guards (`terraform destroy`, `az group delete`/`aks
  delete` of the permanent foundation, `kubectl delete namespace`) **+ SPEND guards** (`terraform apply`,
  `az aks|group|vm create`, `./scripts/up.sh` — a billable session is the owner's call, EUR0 until chosen)
  + force-push to `main` + `curl|sh`. `down.sh`/`check-orphans` are **never** blocked (teardown encouraged).
- **`throttle-git.py`** (PreToolUse·Bash) — **anti-burst**: pauses after ≥5 `git push`/`gh pr create|merge`
  in 180s (a rapid burst once *suspended the owner's GitHub account* — `feedback_throttle_git_automation`).
- **`guard-write.py`** (PreToolUse·Write/Edit) — secrets-in-files, `.git/`, `CLAUDE.md`, app-source in this
  deployment-only repo.
- **`validate-yaml.py`** (PostToolUse·Write/Edit) — advisory YAML syntax check.

These map to the two biggest-blast-radius risks on THIS lab: **unintended spend** (the ephemeral-cost
model, `agent-finops.md`/`cloud-ops.md`) and **a GitHub burst** (the suspension incident).

## Where to start a task
Significant new capability → **plan first** (`bmad.md` scaled to the delivery path; `/grill-me` to
pressure-test the requirement) → surface options + a recommendation (`ai-native-engineering.md`) →
implement surgically (`agent-engineering-principles.md`) → test (`testing.md`) → verify live before
"done". No `terraform apply` or spend without the owner.
