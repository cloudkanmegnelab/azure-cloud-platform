---
name: grill-me
description: Adversarially pressure-test a requirement BEFORE building it — surface unstated assumptions, demand measurable success criteria, and challenge whether it should be built at all. Use at delivery-path triage, when a request is vague or large (Path-B/C new capability/product), or whenever you're tempted to start coding without a plan. Triggers on — "grill me", challenge this requirement, pressure-test, is this the right thing to build, before I start, forge this idea.
---

# /grill-me — challenge the requirement before writing any code

The cheapest bug to fix is the feature you never built. This skill is the front door to the planning
discipline: it forces the request through an adversarial pass so you build the *right* thing, aligned with
`agent-engineering-principles.md` (think before coding) and `bmad.md` (plan first, scale to the delivery
path). It wraps what BMAD already offers (`/bmad-forge-idea`, `/bmad-advanced-elicitation`) into one gate
you run *before* committing to a PRD or a diff.

## When to run it
- A new capability / product (Path-B/C) — **always**, before the plan.
- A request that's vague, big, or where the success criterion isn't stated.
- Any time you catch yourself about to edit code without having named an assumption.
- Skip for a Path-A one-liner or a Path-E hotfix (just fix + verify).

## The grilling (produce this, don't skip sections)

1. **Restate the request** in one sentence — the actual outcome wanted, not the solution asked for.
   (If the user asked for a solution, surface the underlying *problem* behind it.)

2. **Unstated assumptions** — list the load-bearing ones. For each: is it verifiable from the repo/docs?
   If not and it matters, it becomes a question below — don't guess.

3. **The hard questions** (pick the ones that bite; aim for 3–5, not a survey):
   - **Scope:** what's explicitly *out*? What's the smallest version that delivers value?
   - **Success criteria:** what measurable thing proves this is done and good? (ties to
     `agent-engineering-principles.md` #4 and `agent-evaluation.md` for anything that reasons)
   - **Failure modes:** how does this break in production? What's the blast radius / rollback?
   - **Simplest alternative:** is there an Azure-native / already-adopted / existing-module option that
     avoids building this? (`reuse-first.md`) — name what you'd reject and why.
   - **Cost:** infra + token cost of building *and maintaining* it (`agent-finops.md`). Worth it?
   - **Ownership:** who decides the trade-offs here — is this the human's architecture call
     (`ai-native-engineering.md` phase A)?

4. **Should it be built at all?** Steelman *not* doing it, or doing a smaller version. Over-engineering
   and speculative generality are blockers, not nits (`clean-code.md` YAGNI).

5. **Verdict** — one of:
   - **Hardened** — clarified + scoped; here's the measurable success criterion → proceed to plan.
   - **Clearer** — needs these specific answers from the owner first (ask them).
   - **Killed / shrunk** — don't build it / build this much smaller instead, because …

## Output contract
End with **the measurable "Done =" criterion** the work will be judged against, and the recommended
**delivery path (A/B/C/E)**. Do not proceed to implementation until the verdict is *Hardened* (or the owner
overrides). If the request is genuinely a Path-C product, hand off to `bmad.md` (PRD → architecture → epics
→ sprint gate); `/grill-me` is the triage that precedes it, not a replacement for it.
