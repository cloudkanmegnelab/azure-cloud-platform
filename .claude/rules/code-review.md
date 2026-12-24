# Code Review Standard — reviewer discipline (adapted from Google eng-practices)

How we review a change on this platform. Adapted from **Google's Engineering Practices — "How to do a code
review"** (`https://google.github.io/eng-practices/review/reviewer/`) and mapped onto our real review
machinery: the **three review layers** (`bmad-compliance.md`), **CODEOWNERS** (`gitops.md`), the **live QA
gate** (`qa-gate.md`), the **test pyramid** (`testing.md`), and the **docs DoD gate** (`documentation.md`).

> **Our reviewer reality (the adaptation).** Code here is largely written by **AI agents**, reviewed in
> **three layers**: (1) `/bmad-build` self-review, (2) **`/bmad-code-review` in a FRESH context** — the
> independent pass that has no memory of writing the code (this *is* the "second pair of eyes"), (3) the
> **human CODEOWNERS** approval that gates prod. Google's reviewer principles apply to layers 2 + 3; the
> owner is the final reviewer. Scale review depth by **delivery path** (A/B/C/E — `bmad-compliance.md`).

## The Standard — the one principle above all
> **Approve a change once it DEFINITELY IMPROVES the overall code health of the system — even if it isn't
> perfect.** There is no perfect code, only *better* code. The reviewer's job is to stop health from
> degrading, **not** to block forward progress on polish.

- Codebases rot through **small** health decreases under time pressure — guard against that, but don't
  demand flawlessness.
- A merely-preferred improvement → prefix **`Nit:`** (non-blocking). A teaching point → say so.
- **Facts & data > opinion. Design is engineering, not taste** (`architecture-strategy.md`). The **style
  guide / linters are authoritative**; on anything they don't cover, follow the existing pattern — don't
  impose personal style. **Consistency wins** unless the existing pattern genuinely degrades health.
- **Never deadlock a change over a disagreement.** Resolve on principle; if stuck, escalate (owner call /
  an ADR) — a stalled CL helps no one.

## What to look for (the reviewer checklist — in priority order)

> **The definition of "clean" (naming, complexity, SRP/YAGNI/DRY, comments-explain-why, error handling) is
> `clean-code.md`** — the measurable rules there are enforced deterministically at **`testing.md` L0**
> (linters fail CI); the rows below are where this review judges the *non-mechanical* ones.

| Focus | What to check | Our hook |
|---|---|---|
| **Design** (most important) | do the pieces fit? does this belong here vs a module/library? boundary-crossing? | SA artefact set; `architecture-strategy.md` (module vs new service); the governance gate |
| **Functionality** | does it do what's intended + good for users? **edge cases, concurrency (races/deadlocks), think like a user** | the live **QA gate** (`qa-gate.md`) is the backstop |
| **Complexity** | simpler possible? **no over-engineering / speculative generality** — solve today's problem (YAGNI) | `architecture-strategy.md` anti-patterns |
| **Tests** | right layers **in the same CL**; tests **actually fail when code breaks**; not mock-only | `testing.md` L0–L4 + tier rules; **traceability matrix** for Path C |
| **Naming / Comments** | names say what they are; comments explain **why**, not what; flag stale comments/TODOs | — |
| **Style** | linter-clean; `Nit:` for non-mandatory; **keep style changes out of a logic CL** | CI L0 (ruff/golangci/eslint/yamllint) |
| **Consistency** | matches the codebase; file a cleanup bug for pre-existing drift rather than block | — |
| **Documentation** | READMEs / as-built map / ADR / runbook updated **in the same effort** | `documentation.md` DoD gate; `documentation-standard.md` |
| **Every line** | read **every** assigned line; can't understand it → ask (next reader won't either); pull a specialist for security/concurrency/a11y | — |
| **Context** | judge the diff against the **system as a whole** — is the file/system getting more complex overall? | — |
| **Good things** | **call out what was done well** — mentoring value is often higher than catching a flaw | `evidence-and-proof.md` |

## Navigating a review (the order)
1. **Broad view first** — read the description; should this change exist *at all*? If not, say so **now**,
   politely, with reasoning + an alternative.
2. **Main parts first** — review the core-logic file(s) first and **send major design feedback immediately**
   (before the rest) — a redesign is cheapest caught early. If the change is too big to find the core →
   ask to **split into small, stackable CLs**.
3. **The rest in sequence** — once no major flaw remains, go file-by-file; **read the tests first** to learn
   what it's meant to do. (`/bmad-walkthrough` for risky diffs — auth/schema/public-API/security.)

## Speed
- **Respond within one business day** (not necessarily *finish* — respond). Fast *responses* matter more
  than fast *turnaround*: many quick round-trips beat one slow pass.
- Don't interrupt your own focused work to review — do it at a natural breakpoint; the context-switch cost
  to you exceeds the brief wait.
- **`LGTM` + comments** when you trust the author to handle the minors (the AI layer makes this cheap).
- **Never trade the standard for imagined velocity.** The real speed-up is the compounding effect of
  consistent standards + fast responses + the AI first-pass.

## How to write review comments
- **Comment on the code, never the person.** *"This concurrency adds complexity with no benefit I can see →
  single-threaded is better here,"* not *"why did **you** use threads?"*
- **Explain why** — your intent / the best practice / how it improves health, not just a directive.
- **It's the author's job to fix it, not the reviewer's** — prefer **pointing out the problem** (they learn,
  often find a better fix); give a direct prescription only when it genuinely helps/speeds.
- **Label severity explicitly:** **`Nit:`** (trivial) · **`Optional:`/`Consider:`** (good idea, not required)
  · **`FYI:`** (informational, not this CL). Unlabelled = expected to address.
- **Unclear code → ask them to REWRITE it, don't accept an explanation in the PR thread** — *"explanations
  written only in the review tool don't help the next reader."* Push clarity into the code/comments.

## Handling pushback
- **The author may be right** — they're closer to the code; if their reasoning holds on *health* grounds,
  concede. Otherwise keep advocating, politely, showing you *heard* them (health improves in small steps).
- **Politeness, not leniency, prevents upset** — resentment comes from *how* a comment is written, not from
  insisting on quality.
- **"I'll clean it up in a later CL" → no.** New complexity is **cleaned up before submission unless it's an
  emergency**. Pre-existing/out-of-scope problems → **record them** in `deferred-work.md` (or a filed issue
  + a `TODO(#issue)`), don't block but don't let them vanish. (This is our `deferred-work.md` discipline.)

## The merge path & the `--admin` accepted-risk determination
- **Default = plain `gh pr merge --squash`.** The `main` rulesets are already scoped so a PR touching **no
  CODEOWNERS path** (docs, templates, most of `.github/workflows/`) needs **no review** → it merges plainly.
  `--admin` is **never** the default (proven: platform-docs #303, gitops #1863 merged with no `--admin`).
- **`merge-gate` is a REQUIRED status check** (gitops ruleset) — an always-on, zero-false-positive
  conflict-marker scan on every PR. It blocks the exact class that reached `main` via `--admin` in #1860.
- **`--admin` on gated PRs — accepted risk (solo, 2026-10-17).** A second *independent human* approver
  doesn't exist (solo), so a CODEOWNERS-gated PR (prod overlays, `services/*/helm`, `apps/`, `helm-values/`,
  `.claude/`, security) can't get a non-self approval — and we **don't fake one** (no review-bot, owner's
  choice; the ready design is `[[reference_review_bot_approve]]` if that ever changes). Closed as an
  **accepted risk**, not a hidden gap (same style as the DORA tester-independence determination):
  - Gated PRs merge via **`--admin` as logged break-glass, only after the owner confirms `merge-gate` + CI
    are green** (because `--admin` bypasses those too → the control is *looking first*).
  - **Compensating controls:** `merge-gate`/CI (machine) + the fresh-context `/bmad-code-review`
    (independent perspective) + the owner's pre-merge eyeball.
  - **Revisit trigger:** a second engineer joins, or a real-prod / real-PII claim → add the review-bot
    (`[[reference_review_bot_approve]]`) or a human reviewer.

## The solo merge-readiness sequence (review runs WITH CI; merge waits for ALL gates)
The enterprise PR rule is *review and CI run in parallel, but merge needs both green.* **Solo, the
"second independent human" axis collapses onto the FRESH-CONTEXT pass** (`/bmad-code-review`, which has
no memory of writing the code — this *is* the peer-review substitute, not a nicety). Sequence per PR,
scaled by delivery path:
1. **Fast checks first (fail-fast).** L0 lint/format/compile + the `merge-gate` conflict-scan gate
   **before** the expensive L2–L4 jobs spin up (`testing.md` fail-fast rule) — don't spend a review pass
   *or* wall-clock on a diff that fails `ruff` in 20s. (The solo win isn't a reviewer's time — it's yours.)
2. **Review in PARALLEL with CI** — start `/review-pr` (local, no CI/API cost) or the fresh-context
   `/bmad-code-review` the moment the diff exists; **do not wait for CI to finish** to begin reading.
   Path B/C: the fresh-context pass is **required before merge** (`bmad-compliance.md` review layer 2).
3. **Full CI green on the LATEST sha** — L0–L4 (`testing.md`); required checks evaluate the head commit,
   never a stale one.
4. **Live QA gate (L5)** for a service heading to prod — `qa-gate.md`, against the running dev deploy;
   blockers gate the promotion PR. Green CI is **not** sufficient to promote.
5. **Owner eyeball → merge.** Non-gated / docs PR → plain `gh pr merge --squash` (no `--admin`).
   CODEOWNERS-gated PR → `--admin` as **logged break-glass, only after confirming `merge-gate` + CI are
   green** (it bypasses them → the control is *looking first*; the accepted-risk determination above).

**New commits after a review pass** re-trigger CI on the new sha **and** require re-running the
fresh-context pass on the **changed surface** — a prior "clean" verdict does **not** carry to a changed
diff. (This is the solo analogue of team "dismiss stale approvals": there's no
`required_approving_review_count` to auto-dismiss — the discipline is manual, so it's stated here.)

**Deliberately NOT adopted (team-only — no solo value):** a human merge queue · 2-reviewer-for-critical ·
iteration/stale-approval automation. The **CODEOWNERS-on-prod-paths gate + the live QA gate** substitute
for them (same reasoning as the `--admin` determination — we don't fake a second approver).

## Reviewing AI-generated code — the failure-mode hunt + the before-merge checklist

Almost all code here is AI-written. **Treat it like a confident junior dev's first draft: never
rubber-stamp it because it compiles or looks cleanly formatted.** The general checklist above still
applies; this section adds the hunt for failure modes that are **specific to AI-generated code** — the ones
a human-oriented review misses. Layer the defence, cheapest first:

**Layer 1 — deterministic, before any human brainpower** (already wired; just confirm it ran):
`pre-commit` + CI **L0** (types, lint, static analysis — `clean-code.md`), secrets scan (gitleaks +
`guard-write.py`), and **dependency integrity** (`twelve-factor.md` #2 — see below). If L0 is red, stop; don't review a diff that fails `ruff`/`tflint`.

**Layer 2 — independent tests, not circular ones.** The sharpest AI trap: when **the same agent writes
the implementation AND the tests**, green CI is *tautological* — the tests assert what the code does, not
what the requirement needs. So: **trace every assertion back to a real requirement / AC / edge case**, not
to the implementation; a mock that encodes a wrong assumption stays green while prod fails (`testing.md`
mock discipline). Confirm the tests would **fail if the code were wrong** (mutate a line, see red). The
live **QA gate** (`qa-gate.md`) is the backstop for behaviour the tests can't prove.

**Layer 3 — the AI-specific hunt (read the diff for THESE):**
| Failure mode | What to look for | Caught/helped by |
|---|---|---|
| **Hallucinated APIs / invented deps** | a method/flag/package that doesn't exist; a plausible-but-wrong signature; **slopsquatting** (a made-up package name) | `twelve-factor.md` #2 dep-integrity; verify against real docs |
| **Quiet scope drift** | edits to **unrelated or generated files**, a diff bigger than the described change | `agent-engineering-principles.md` (surgical); review the diff *scope* first |
| **Security shortcuts** | missing input sanitisation (path traversal, SQLi), **home-rolled crypto** instead of a std lib, **secrets in logs**, auth check skipped | the security review gate (`bmad-compliance.md`); gitleaks |
| **Reimplemented shared utilities** | a helper/util rebuilt instead of the existing one | `reuse-first.md` |
| **"Struggle tells"** | placeholder `TODO`s, defensive checks stacked 5-deep, inconsistent naming vs the codebase, dead/duplicated branches | `clean-code.md` (delete-don't-accumulate; consistency) |
| **Ignored constraints** | the spec/ADR said X, the code quietly did Y | the SPEC/ADR (`decision-records.md`); `/bmad-walkthrough` |

**Layer 4 — the plan + diff scope early** (point 4): catch architectural surprises, migrations, or public
API changes **before** reviewing a 1,000-line cleanup — "broad view first" above + the governance gate.

### The before-merge checklist (run this — scale by profile/path)
- [ ] **L0 green** (pre-commit + CI: types/lint/static) + secrets scan clean.
- [ ] **Dependency integrity** — every new dep is **real, maintained, licence-compatible**; vuln scan clean.
- [ ] **Tests are independent** — assertions trace to requirements/edge cases, not to the impl; they fail when the code is wrong; mocked boundaries have an L2/L3 behind them (`testing.md`).
- [ ] **AI-hunt pass** — no hallucinated APIs, no scope drift, no home-rolled crypto / unsanitised input / secret-in-log, no reimplemented util, no struggle-tells.
- [ ] **Diff scope matches the description** — no surprise migration / public-API / unrelated-file change.
- [ ] **Fresh-context AI review** (`/bmad-code-review`, layer 2 — not the session that wrote it) — Path B/C **required**.
- [ ] **Live QA gate** (`qa-gate.md`) for a service going to prod — blockers gate promotion.
- [ ] **Human eyeball + comprehension** — could the owner explain *why* this is built this way (`ai-native-engineering.md`)? Then merge per the sequence below.

**Scale by profile (`workload-profiles.md`):** 🏢 enterprise runs the **full** hunt + the security review + the QA gate (regulated); 🚀 startup runs the **deterministic layers + the AI-hunt + a focused test/eval pass**, sized to the MVP surface — but the **secrets / dependency-integrity / circular-test** checks are never skipped on either. A Path-A one-liner gets the deterministic layers + a targeted smoke; the full hunt is Path B/C.

## Relationship to the gates (don't double-count)
Review (this) + **CI** (`testing.md` L0–L4) + the **live QA gate** (`qa-gate.md`, L5) + **CODEOWNERS**
(the merge enforcement) are **distinct** evidence — none replaces another. This file governs *human/AI
judgement*; CI + Gatekeeper + CODEOWNERS are the *deterministic* enforcement (`agentic-guardrails.md`).

Related: `clean-code.md` (the definition of "clean" + the deterministic linter floor), `bmad-compliance.md`
(the 3 review layers + path sizing), `gitops.md` (CODEOWNERS gate), `qa-gate.md`, `testing.md`,
`documentation.md`, `ai-native-engineering.md` (comprehension > green check), `architecture-strategy.md`.
Upstream: Google eng-practices reviewer + CL-author guides.
