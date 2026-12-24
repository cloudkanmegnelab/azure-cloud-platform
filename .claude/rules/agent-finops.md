# Agent FinOps — spend discipline (infra tokens + LLM tokens)

Cost is a first-class engineering constraint on this lab, and it has **two meters** (ADR-0004), both of
which an agent session can move:

| Budget | Ceiling | Own RG | What moves it |
|---|---|---|---|
| **Infra** | **≤ 30 €/mo** | `rg-platform-foundation` + ephemeral | a cluster left running, a leaked disk/IP/LB, Container Insights on |
| **Tokens** | **≤ 20 €/mo** | `rg-ai-tokens` | LLM calls — the agent's own context burn + the app's inference |

**The alert is not the control — teardown + terseness are.** Budgets at 20/25/30 only *warn*; the real
guards are `down.sh` + `nightly-destroy@21h` + `check-orphans` (infra) and the habits below (tokens).

## Infra token discipline (the €0-when-idle contract)
- **Destroy, don't stop** (`cloud-ops.md` golden rule 1). A stopped cluster still bills disks + public IPs.
- **No `terraform apply` without the owner.** An agent never starts a billable session unprompted.
- **Leave nothing behind:** after any infra work, the session isn't done until `check-orphans.sh` is clean
  (no stray disks / public IPs / `MC_*` RGs / Standard LB). Silent leakage is the top infra-cost failure.
- **Keep the OFF switches off:** Container Insights / Log Analytics / Defender stay disabled; obs is
  self-hosted Prometheus/Grafana. Don't "just enable" a paid Azure add-on to debug — it's rarely cheap.

## LLM token discipline (the agent's own cost-per-task)
Treat my own output + context as metered spend (this is the *Caveman* lesson made into a rule):
- **Terse by default.** Answer the question; don't narrate options I won't take or re-explain settled
  decisions. Conversational turns stay short; detail goes where it's durable (a rule/doc), not re-typed.
- **Don't re-read what I've already read.** The harness tracks file state — no verify-by-re-reading a file
  I just edited. Read the slice I need, not whole files.
- **Model-route by task shape.** Mechanical / high-volume / low-judgement work (lint fixes, file moves,
  broad fan-out search) → a cheaper tier (Haiku / `Explore` subagent). Architecture, security, tricky
  diagnosis → the strong model. Don't run Opus to rename a variable; don't run Haiku to design a schema.
- **Delegate fan-out, keep the conclusion.** Reading across many files → an `Explore`/subagent that returns
  the answer, not the file dumps, so the main context stays small.
- **Scale effort to the delivery path** (`bmad-compliance.md`): a one-liner doesn't get a workflow; a
  Path-C audit does. Don't spawn a 10-agent workflow for a trivial task.

## Measure it (cost-per-completed-task)
- Infra: `./scripts/cost-report.sh` logs each session so the roadmap slips *visibly*, not silently
  (PLAYBOOK.md post-session checklist).
- LLM: app inference routes through **LiteLLM → the `ai-gateway` Langfuse project** for per-call cost +
  tokens (`llmops.md` lineage, now Contabo/lab-hosted). The agent target is **cost *per completed task***,
  not raw tokens — a cheap run that produces nothing is the expensive one. See `agent-evaluation.md` for
  tying quality to that cost.

> **Interview framing (this is the FinOps competency, `docs/role-competency-matrix.md`):** "the budget
> alert is not the control, the teardown is" — ephemeral-by-default + tag-scoped budgets + orphan sweep +
> model routing + cost-per-task. Harness engineering, not accounting.
