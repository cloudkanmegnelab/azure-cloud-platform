# ADR 0001 - Cadrage decisions (the 5 open questions, settled)

**Status:** Accepted · **Date:** 2026-12-10 · **Owner:** @KanmegneTabouguie

The AKS lab cadrage left 5 decisions open before writing Terraform. Settled here.

| # | Decision | Choice | Rationale |
|---|---|---|---|
| 1 | **Azure account** | Existing **Pay-As-You-Go** subscription (`fd0b9d4a-…`) + **budget alerts 15/24/30 €** | already active, Azure OpenAI already deployed there. If Students/sponsorship **credits** exist (check Cost Management), they cover it. |
| 2 | **Token provider** | **Azure OpenAI + Azure AI Foundry via the LiteLLM gateway** (multi-provider) | no lock-in; open models (Llama/Mistral/Phi) + GPT + Claude behind one gateway, one 20 € envelope, one `max_budget` cap |
| 3 | **Session cadence** | **12 sessions × 8h/mo**; `nightly-destroy` at **21:00** | user's real cadence; destroy in the evening, clear of work + the backup window |
| 4 | **Exposure** | **Traefik (Gateway API)** | **consistency** with `shared-infra`/Contabo (one reverse-proxy mental model across substrates). Envoy Gateway is the overridable alternative. |
| 5 | **Repo visibility** | **Public from the start** | portfolio-first; safe because **zero secrets in Git** (GitHub OIDC for Actions, Workload Identity for pods) |

## Consequences
- The **ephemeral-destroy** model is the cost control (not `az aks stop`). Budget alerts warn; auto-destroy
  protects.
- **everything-as-code**: the cluster is created/destroyed via **Terraform**, never the portal (the portal
  is for exploring only).
- Traefik unifies ingress across the lab + the always-on box.
- Public repo → the discipline of OIDC / Workload Identity / no-secrets-in-Git is mandatory from day 1.

## Open/revisit later
- Confirm whether the PAYG subscription carries credits (portal → Cost Management).
- `secondary` cluster (multi-cluster / DR demo) - add when the single-cluster labs are done.
