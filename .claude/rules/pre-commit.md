# Pre-Commit Standard — the local, language-agnostic commit gate (every repo, any stack)

**The constraint (always-on):** **every repo commits a `.pre-commit-config.yaml`** and runs
[`pre-commit`](https://pre-commit.com) — **regardless of language or framework.** It is the fast, local,
deterministic gate that catches issues *at `git commit`* (whitespace, merge markers, secrets, lint) before
they ever reach CI — for **any author and any tool** (human, agent, script). One config, many languages;
pre-commit is itself language-agnostic (it manages per-language hooks for you).

## Three deterministic layers — don't conflate them (defence in depth)
Each fires at a different moment; none replaces another.

| Layer | Fires… | Scope | Bypassable? |
|---|---|---|---|
| **Claude Code hooks** (`agentic-guardrails`, `.claude/hooks/`) | on a **tool call** (PreToolUse) | the **agent's** keystrokes only | no (for the agent) |
| **pre-commit** (this) | on **`git commit`**, locally | **every** author/tool; the whole staged diff | yes — `--no-verify` (→ CI is the backstop) |
| **CI** (`testing.md` L0–L4) | on **push / PR** | authoritative, server-side | **no** — the gate of record |

Because pre-commit is bypassable, **CI runs the same hook set** (`pre-commit run --all-files` as the L0
job) → the config is the **single source of truth** for the lint floor, and a `--no-verify` bypass can't
reach `main`. Don't maintain two separate hook lists (local vs CI) — run pre-commit in both.

## The universal baseline (language-agnostic — EVERY repo gets these)
From `pre-commit/pre-commit-hooks` + a secrets scanner — they apply no matter the stack:
`trailing-whitespace` · `end-of-file-fixer` · `mixed-line-ending` · `check-added-large-files` ·
`check-merge-conflict` (the local twin of the CI `merge-gate` conflict scan, `code-review.md`) ·
`check-case-conflict` · `check-yaml` / `check-json` / `check-toml` · `detect-private-key` · **a secrets
scan** (`gitleaks`) — the local twin of `guard-write.py`, catching secrets from *any* author, not just the agent.

## Per-language hooks = the `clean-code.md` L0 floor, run at commit time
Wire the **same linters `clean-code.md`/`testing.md` L0 mandate**, as pre-commit hooks, for whatever
languages the repo contains (add only the rows that apply):
| Stack | pre-commit hook(s) |
|---|---|
| Python | `ruff` (+ `ruff-format`) |
| TypeScript/JS | `eslint` (+ `prettier` or `biome`) |
| Go | `golangci-lint` |
| Terraform/HCL | `terraform_fmt` · `terraform_tflint` · `terraform_checkov` (IaC security) |
| YAML / Helm | `yamllint` · `kubeconform` (exclude `**/templates/` + vendored `charts/` — they carry `{{ }}`) |
| Dockerfile | `hadolint` |
| Shell | `shellcheck` |
| Markdown (docs-as-code) | `markdownlint` (lenient; docs are first-class here) |

## Per profile (`workload-profiles.md`) — same baseline, scaled strictness
Both profiles get the **full universal baseline + secrets scan** (non-negotiable). The **per-language
strictness** scales like `clean-code.md`: 🏢 enterprise holds the judgement linters firm; 🚀 startup keeps
the baseline + secrets + the language linter but may run heavier/slow hooks (checkov, full type-check) in CI
only, to keep the local commit fast. Keep the **local** hooks fast (< a few seconds) — slow hooks belong in CI.

## New-repo gate + setup (`conventions.md` standardisation)
A repo isn't standardised until it has:
```bash
# .pre-commit-config.yaml committed (baseline + the repo's languages), then once per clone:
pipx install pre-commit        # or: brew install pre-commit / pip install pre-commit
pre-commit install             # installs the git hook
pre-commit run --all-files     # first full pass (fix the fallout)
pre-commit autoupdate          # pin each hook repo to its latest rev
```
Reference config: this repo's own **`.pre-commit-config.yaml`** (Terraform + YAML/Helm + Python + Markdown +
the universal baseline + gitleaks).

## Don't
- Don't skip pre-commit for "it's just infra/docs" — the baseline (secrets, merge markers, whitespace,
  large files) is **language-agnostic** and applies to every repo.
- Don't `git commit --no-verify` to dodge a failing hook — fix it, or if a hook is genuinely wrong, tune the
  config (with a comment) so CI (which re-runs it) agrees. A silent bypass just moves the failure to CI.
- Don't duplicate the hook list in a separate CI lint script — run `pre-commit run --all-files` in CI.
- Don't put slow hooks (full test suite, checkov on a huge plan) in the **commit** stage — CI owns those.

> **Decision note (`decision-records.md`):** adopting pre-commit is a low-controversy, reversible dev-tooling
> convention (Path A) — no ADR needed; **this rule file is the record**. The *per-repo* config is a Path-A
> setup item, not a boundary decision.

Related: `clean-code.md` (the L0 linter floor these hooks run), `testing.md` (L0 in CI — run pre-commit
there), `agentic-guardrails` (the agent-keystroke layer), `conventions.md` (new-repo standardisation),
`workload-profiles.md`, `code-review.md` (the `merge-gate` conflict scan this mirrors locally).
