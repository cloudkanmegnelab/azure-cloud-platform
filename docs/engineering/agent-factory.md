---
title: Agent Factory
sidebar_position: 1
description: The agentic SDLC governance for this repo — the constitution, deterministic gates, two workload profiles, and the dev workflow.
---

# Agent Factory — the agentic SDLC for this lab

This repo is built with AI agents (Claude Code / Codex). The **Agent Factory** is the governance that makes
that repeatable, safe and measurable: a **constitution** (auto-loaded rules), a **deterministic gate layer**
(hooks + pre-commit + CI), and **on-demand skills**. It lives in `.claude/` and is version-controlled with
the repo, so every agent working here runs with the same engineering discipline.

> **Why it exists:** turn "AI writes the code" from a confident-junior's-first-draft risk into a
> *controlled, reviewed, measured* delivery process. This page is the as-built **map**; the rules
> themselves are the source of truth (linked below — not restated here).

## The constitution — 32 auto-loaded rules

Every session loads `.claude/rules/*.md`. Two groups:

- **Portable engineering discipline** — clean-code, code-review, testing (the L0–L5 pyramid + taxonomy),
  BMAD + delivery paths, documentation, project-governance, twelve-factor, qa-gate, reliability & game-days,
  LLMOps, schema-ERD, diagrams-as-code, evidence-and-proof, tech-stack-selection, software-evaluation,
  agile-execution, architecture-strategy, ai-native-engineering.
- **Cloud-native / behaviour** — `cloud-ops` (the live Azure infra), `workload-profiles` (the
  enterprise/startup lens), `agent-engineering-principles` (think-first / simple / surgical / goal-driven),
  `agent-finops` (token + two-budget cost discipline), `reuse-first`, `agent-evaluation`,
  `codebase-exploration`, `decision-records` (ADR + trade-offs), `pre-commit`, `application-security`.

→ Source: [`.claude/rules/`](https://github.com/cloudkanmegnelab/azure-cloud-platform/tree/main/.claude/rules)
· entry point [`AGENTS.md`](https://github.com/cloudkanmegnelab/azure-cloud-platform/blob/main/.claude/rules/AGENTS.md).

## The deterministic gate layer (defence in depth)

A rule makes a violation *rare*; a gate makes it *impossible*. Three layers fire at different moments:

```mermaid
flowchart LR
  A["Agent keystroke<br/>(.claude/hooks)"] --> B["git commit<br/>(pre-commit)"] --> C["Pull request<br/>(CI)"]
```

| Layer | Fires | Enforces |
|---|---|---|
| **Hooks** (`.claude/hooks/`, 4) | on a tool call | `guard-bash` (destroy + **spend** guards — no `terraform apply`/`az ... create` by the agent), `guard-write` (secrets / app-source), `throttle-git` (anti-burst), `validate-yaml` |
| **pre-commit** (`.pre-commit-config.yaml`) | `git commit`, any author | secrets (gitleaks), YAML, terraform fmt/tflint, ruff, shellcheck, the universal baseline |
| **CI** ([Security & Quality Gates](https://github.com/cloudkanmegnelab/azure-cloud-platform/actions)) | pull request | re-runs pre-commit (single source of truth) + Trivy IaC scan |

→ [hooks](https://github.com/cloudkanmegnelab/azure-cloud-platform/tree/main/.claude/hooks) ·
[`agentic-guardrails`](https://github.com/cloudkanmegnelab/azure-cloud-platform/blob/main/.claude/rules/pre-commit.md) · see also the [Security posture](../security/posture.md).

## On-demand skills (3)

Pulled when a task matches — they don't tax every session:

- **`grill-me`** — adversarially pressure-test a requirement before building (scope, success criteria, kill-or-shrink).
- **`threat-model`** — the STRIDE workflow → risk register → engineering tasks (template: [threat-model](../templates/threat-model.md)).
- **`drawio-diagrams`** — editable Azure/vendor-icon diagrams, generated + drift-checked (see [ADR-0006](../adr/0006-adopt-drawio-skill.md)).

## Two workload profiles — the rigor dial

The lab builds for two scenarios on the same platform; the profile sets *how much* rigor, not *whether*:

| | 🏢 Enterprise — `ktayl` | 🚀 Startup — `retrieva` |
|---|---|---|
| Question | a correct, auditable, regulated IS | ship an AI product fast |
| Architecture | modular-monolith-first | cloud-native, autoscale, canary |
| Default delivery path | B/C (governance gate, SA artefacts, threat model) | A/B (lean, MVP, backfill) |
| Testing | full L0–L5 + live QA gate | critical-path + eval for the RAG |
| AI | governed, human-in-the-loop | RAG **is** the product (LLMOps + eval core) |

→ [`workload-profiles.md`](https://github.com/cloudkanmegnelab/azure-cloud-platform/blob/main/.claude/rules/workload-profiles.md).

## The dev workflow (scaled by delivery path)

```
grill-me (pressure-test) → plan (BMAD, sized to path A/B/C/E) → build surgically
  → test (L0–L5) → fresh-context AI review → live QA gate (prod-bound) → human review → merge
```

- **Decisions** (architecture / stack / tool / security boundary) leave an **ADR** with trade-offs
  ([decision-records](https://github.com/cloudkanmegnelab/azure-cloud-platform/blob/main/.claude/rules/decision-records.md); index: [ADRs](../adr/index.md)).
- **No `terraform apply` / billable spend by the agent** — a session is the owner's call (`guard-bash` + `agent-finops`). Cost stays €0 when idle.

## Related
[Security posture](../security/posture.md) · [ADR index](../adr/index.md) · [Master Plan](../00-master-plan.md) ·
[`.claude/rules`](https://github.com/cloudkanmegnelab/azure-cloud-platform/tree/main/.claude/rules).
