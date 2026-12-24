# Decision Records — no significant decision ships without trade-offs + an ADR

**The always-on principle:** every significant decision is made by **weighing real alternatives against the
actual constraints**, and the *why* is **recorded in an ADR** — not left in a chat, a commit message, or
someone's head. "It works" is not a decision; *"we chose X over Y and Z because, trading off A for B"* is.
This rule makes that single discipline explicit, because it was previously scattered across
`ai-native-engineering.md` (surface options), `evidence-and-proof.md` (trade-offs = the problem-solver
signal), `project-governance.md` (ADR = SA artefact #3), `software-evaluation.md` / `tech-stack-selection.md`
(ADR for adopt/stack) — and a scattered rule gets skipped.

> **The two steps that separate a technician from an engineer are Options and Trade-offs** (the
> `evidence-and-proof.md` case-study steps #3/#4). Never skip them. This is also the cert signal (BC01/BC02)
> and the single strongest thing an interviewer probes: *"what else did you consider, and why not?"*

## What counts as "significant" (scale by delivery path — `bmad-compliance.md`)
An ADR is required for a decision that is **hard to reverse, crosses a boundary, or others will ask "why"
about in 6 months.** Concretely:
- 🔴 **Always** — architecture/service granularity (`architecture-strategy.md`), **tech-stack choice**
  (`tech-stack-selection.md`), **adopting a third-party tool** (`software-evaluation.md`), a
  security/auth/data-model/network boundary (the `bmad-compliance.md` governance gate), a cloud-resource
  adoption, an irreversible infra choice (the azure `docs/adr/` set — e.g. ephemeral-by-default, the
  three substrates, the cost model).
- 🟡 **When it bends the design** — a non-obvious implementation choice a future reader would question.
- — **Not** for a one-line fix / config tweak / a choice the linter or an existing ADR already settles
  (don't write an ADR to restate a rule — **link it**).

## The ADR format (matches the live `docs/adr/` set)
```
# ADR NNNN — <title>
Status: Proposed | Accepted | Superseded by ADR-MMMM   ·   Date: YYYY-MM-DD   ·   Owner: @handle

## Context      the forces at play — the real driver + constraints (cost, scale, regulation, time)
## Options      2–3 REAL alternatives actually considered (not strawmen)
## Trade-offs    for EACH option: what it wins / loses against the constraints  ← the non-skippable step
## Decision     what we chose + why it beats the others on the constraints that matter
## Consequences what this now commits us to (good + bad), and what it forecloses
## Alternatives rejected + the one-line why (so "why not Y?" is already answered)
## Related      ADRs it supersedes/depends on, the PR, the case study
```
Where: **infra/deployment decisions → this repo's `docs/adr/`** (continue the `000N` sequence); **a
product's own decisions → `<repo>/docs/architecture/adr/`**. An ADR is **append-only + immutable** — you
don't edit an Accepted one, you **supersede** it with a new ADR (status chain), so the history of *why it
changed* survives.

## Per profile (`workload-profiles.md`) — scale the ADR, never skip the trade-off
- 🏢 **Enterprise (ktayl):** fuller ADR + the SA artefact set (`project-governance.md`); regulated decisions
  also map triggered frameworks (`bmad-compliance.md` regulatory layer). Auditable is the point.
- 🚀 **Startup (retrieva):** a **lightweight one-page ADR** is fine — but Options + Trade-offs + Consequences
  are **still mandatory**. "Move fast" is a reason to keep the ADR short, **never** a reason to not record
  the why; the undocumented shortcut is the one that bites in month three.

## How I (the agent) apply it (ties to `ai-native-engineering.md`)
For a significant decision I **surface 2–3 options with their trade-offs and a recommendation**, and the
**owner makes the call** (phase A is theirs) — I don't decree. Once decided, the ADR is written **in the
same effort** as the work (a Definition-of-Done item, like the as-built doc and the tests — not a
follow-up). Facts & data over opinion; design is engineering, not taste (`code-review.md`).

## Don't
- Don't ship an architecture/stack/tool/boundary decision with no ADR, or an ADR with no **Trade-offs** /
  no **real alternatives** (one option + a conclusion is not a decision record).
- Don't edit an Accepted ADR to change the decision — **supersede** it (immutable history).
- Don't write an ADR to restate an existing rule/ADR — **link** it (DRY; `agent-finops.md`).
- Don't let "startup / move fast" become "no ADR" — shrink it, don't skip it.

Related: `ai-native-engineering.md` (options + recommendation, owner decides), `evidence-and-proof.md`
(trade-offs = the case-study signal), `project-governance.md` (ADR log = SA #3 + the SDD), `bmad-compliance.md`
(the governance gate records the decision), `software-evaluation.md` / `tech-stack-selection.md` /
`architecture-strategy.md` (the decisions that always need one), `workload-profiles.md`, `documentation.md`
(the ADR↔map pairing).
