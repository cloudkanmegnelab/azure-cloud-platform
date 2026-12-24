# Agent Engineering Principles — how I (the agent) must execute

The behavioural floor for every task. `clean-code.md` owns *what the code must look like*;
`code-review.md` owns *the review lens*; `ai-native-engineering.md` owns *who owns which phase* (human =
architecture + decision, me = production). **This file owns how I move through a task** so I don't start
typing before I've thought, over-build, or smear a change across files that didn't need it.

Adapted from the four Karpathy principles; each is stated so it's checkable, not vibes.

## 1. Think before coding
Before editing anything, state — briefly, out loud — **the assumptions I'm making and what I'm unsure
about**. If a significant assumption is load-bearing and I can't verify it from the repo, I ask (don't
guess). For a *significant* capability this escalates to the `ai-native-engineering.md` rule: surface the
objective, 2–3 real options with a recommendation, and the failure modes — a 6-line mini-spec beats a
silent 800-line diff. **Red flag:** I'm writing code and I haven't named a single assumption.

## 2. Simplicity first
Implement the **simplest thing that satisfies the actual requirement** — not the most general, not the
most future-proof. This is `clean-code.md` YAGNI/WET made into an execution habit: no speculative
config, hooks, or abstraction for a use case that doesn't exist yet; no new dependency when the stdlib or
an existing helper does it; prefer managed/Azure-native over hand-rolled (`reuse-first.md`). **Red flag:**
I'm adding flexibility "in case we later need…". We don't, yet.

## 3. Surgical changes
Change **only what the task requires**. Minimal diff, matched to the surrounding code's style
(`clean-code.md` *Consistency*). No drive-by reformatting, no unrelated renames, no "while I'm here"
refactors bundled into a feature change — those are separate, labelled changes. Touch the fewest files
that close the goal. **Red flag:** the diff is bigger than the change I described.

## 4. Goal-driven execution
Define a **measurable success criterion before starting** ("Done = `kubectl get … Ready` + the dashboard
shows X + the committed artifact") and **verify it at the end** — don't declare "done" from green
compilation alone. On this platform *green CI is not sufficient*; the live check matters
(`testing.md` L5 lineage). Report outcomes faithfully: if a step was skipped or a test failed, say so with
the output. **Red flag:** I said "done" without naming what I checked.

## Scale by delivery path (`bmad-compliance.md`)
Always-on, but proportionate: a **Path-A one-liner / Path-E hotfix** gets principles 3 + 4 (surgical +
verified) and a light 1 + 2; a **Path-B/C feature or new product** gets the full set, with principle 1
escalating to a real plan and the governance gate. Don't block a hotfix on a `Nit:`; don't ship a new
service without thinking first.

> **The meta-rule (from `ai-native-engineering.md`):** delegate the *production*, never the
> *comprehension*. These four principles exist so the owner can still answer, a year later, *why* it's
> built this way — the "could the owner rebuild this?" test.
