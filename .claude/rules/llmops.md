# LLMOps Standard — every custom AI product gets the full observability + prompt template

**The constraint (always-on):** any custom-built product that calls an LLM (RAG, agent, assistant,
extraction…) **MUST** wire the per-product LLMOps template — don't rebuild it ad-hoc. This is **core for the
startup profile** (retrieva — RAG *is* the product) and **governed for the enterprise profile**
(`ktayl-ai-copilot` — HITL, deterministic-rules-then-AI). See `workload-profiles.md`.

Two layers, **one dedicated Langfuse project per product**:
- **Gateway layer (automatic):** LLM calls route through the **LiteLLM gateway** → auto-traced to a global
  `ai-gateway` project + per-call cost/tokens. Nothing to build. (On this lab the gateway + Langfuse run on
  the **ephemeral AKS cluster** or the always-on **Contabo** substrate — wire the app to whichever is live;
  the app only needs the gateway URL + keys in env, `twelve-factor.md` #3/#4.)
- **App layer (mandatory to build):** the product's backend emits its own trace tree + managed prompts to a
  **dedicated Langfuse project**. The five mandatory pieces:
  1. dedicated project + **ESO→Key Vault**-delivered keys + a two-sided NetworkPolicy;
  2. a nested `Trace→Span→Generation` tree with model + token usage;
  3. `sessionId` + `userId` tags; **dev+prod share ONE project** via the `environment` attribute (never a
     2nd project per env);
  4. multi-modal inputs logged as generation input (when non-text — retrieva ingests PDFs/scans);
  5. **prompt management** — prompts in Langfuse (Git = seed + runtime fallback), label-routed
     (prod=`production`, dev=`latest`), trace-linked for version attribution.

Reference implementation: **retrieva** (all five live) — the startup profile's flagship.

## Ties to the two sibling rules (don't conflate)
- **`agent-finops.md`** — the **cost** side: LLM tokens are a metered budget (ADR-0004 ≤20 €/mo); the gateway
  gives per-call cost → the target is **cost-per-completed-task**, not raw tokens.
- **`agent-evaluation.md`** — the **quality** side: tracing tells you *what happened*; an **eval** (dataset +
  scorer/LLM-judge + regression) tells you *whether it's good*. LLMOps without eval is logging, not quality.

> **HOW to wire it → the `wire-llmops` skill** (step-by-step per section + gotchas: ESO-SSA no-op, LiteLLM
> grant-by-model-NAME, ClickHouse-syslog-fills-PVC). Pulled on demand when building an LLM feature. (Swap the
> skill's minicloud infra refs — Vault→Key Vault, the minicloud Langfuse host → the live lab/Contabo host.)

Prod prompt/model promotion goes through the normal gate (a Git change → ArgoCD sync + CODEOWNERS), **never a
manual hot-edit of prod** (`twelve-factor.md` #5).

Related: `workload-profiles.md`, `agent-finops.md` (cost), `agent-evaluation.md` (quality), `cloud-ops.md`
(gateway/Key Vault), `twelve-factor.md` (#3 config, #5 release).
