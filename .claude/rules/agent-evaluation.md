# Agent & LLM-Product Evaluation — measure before you ship

The factory already measures *application* quality (the `testing.md` L0–L4 pyramid + the live L5 gate).
This rule closes the gap the test pyramid can't: **the quality of non-deterministic things** — an LLM
feature's output, and the agent harness itself. "It ran" is not "it's good" for anything that reasons.

**Tooling = Langfuse** (the `langfuse` skill + `llmops.md`). retrieva already has the full per-product
LLMOps template wired (trace tree, prompt management, dataset/experiment support) — reuse it, don't rebuild.

## When evaluation is required (scale by delivery path)
- **🔴 Any custom LLM feature** (RAG, agent, extraction, classifier, LLM-judge) before prod promotion —
  this is Path-C and part of Done, same weight as a passing test suite.
- **🟠 A change to the agent harness itself** (a new/edited `.claude/rules/*.md`, a skill, a hook, a prompt)
  that is meant to change how agents behave — run a regression so the change is *measured*, not assumed.
- **🟢 A one-liner / mechanical change** — no eval; the deterministic tests cover it.

## The minimum eval loop (an LLM feature)
1. **A dataset** of representative inputs with expected properties (not always exact outputs) — the hard,
   the ambiguous, and the adversarial cases, versioned in Langfuse.
2. **A scorer** — deterministic assertions where possible (schema valid, cites a real source, no PII leak),
   an **LLM-judge** where the output is open-ended (with an explicit rubric; never LLM-alone for a
   compliance decision — `reference_retrieva_ai_native_dora` discipline: deterministic rules + AI reasoning
   + human decision).
3. **A run** on every meaningful change → compare against the baseline → **a regression is a blocker**,
   same as a red test. Trace-link each result to the prompt version for attribution.

## The minimum eval loop (the harness)
When I change a rule/skill/prompt intended to shift agent behaviour: keep a small set of representative
tasks, run them before/after, and judge did-it-improve on the dimensions the change targeted (correctness,
surgical-ness, token cost — tie back to `agent-finops.md` cost-per-completed-task). Don't ship a harness
change on intuition that it "feels better".

## Why this is the career-differentiating layer
Per `docs/role-competency-matrix.md` and the AIE target, **evaluation engineering** is what turns "I built
an AI factory" into "I built a *measurable* one". Anyone can wire an LLM call; the competency is proving it
got better (or catching that it got worse) with a dataset + a scorer + a regression gate — the same
rigour the test pyramid gives deterministic code, extended to the parts that reason.

> HOW to wire it → the `langfuse` skill (datasets, experiments, evaluators, CI-gating) + `llmops.md`
> (the per-product template) + `wire-llmops` for a fresh product. Reference: retrieva (all five pieces live).
