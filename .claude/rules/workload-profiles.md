# Workload Profiles — Enterprise vs Startup (the lens every rule bends through)

The lab builds for **two deliberately different workload scenarios** (master-plan §4, ADR-0003). They run
on the *same* Azure platform (same AKS, ACR, Key Vault, Entra, GitOps) but are **engineered to different
rigor** because they answer different questions. This rule is the **single place** that defines the two
profiles and says **how each other rule bends per profile** — so the copied discipline rules don't each
need a per-scenario rewrite.

> **Pick the profile FIRST, then let it set the rigor dial.** Most discipline (clean code, review, docs
> *discipline*) is identical across profiles — it only **scales**. A few rules change *content* by profile
> (stack, test depth, compliance, reliability targets) — those are called out below.

## The two profiles

| | 🏢 **Enterprise — ktayl** | 🚀 **Startup — retrieva** |
|---|---|---|
| What it is | the regulated insurance IS (`ktayl-core` monolith + `ktayl-*`) | a cloud-native AI product (RAG + LiteLLM gateway) |
| The question it answers | *can I build a correct, auditable, regulated enterprise system?* | *can I ship an AI product fast and iterate?* |
| Architecture | **modular-monolith-first** (`architecture-strategy.md`); extract a service only on a forcing-function + ADR | **cloud-native, pragmatic**: HPA/KEDA autoscale, Argo Rollouts canary; split only when it hurts |
| Stack (`tech-stack-selection.md`) | Java 21 + Spring Boot + **Spring Modulith** (boundaries CI-verified); carve-outs Go / Python / C# per forcing-function | Node/Express + **Next.js** (env-agnostic, `window.__ENV__`) + **Python** RAG worker |
| Identity | **Entra ID** (enterprise SSO, Workload Identity on AKS) | **Entra on the lab** / Authentik on Contabo — same image, OIDC issuer per-env |
| Data | Postgres (CNPG-on-AKS or Azure Flexible Server), **schema-per-module** | Postgres + **Qdrant** (vectors) — the RAG store is first-class |
| Default delivery path (`bmad-compliance.md`) | **B/C** — governance gate, SA artefact set, threat model, compliance-by-design | **A/B** — lean, MVP-first, backfill the docs; C only for a real new surface |
| Compliance (`bmad-compliance.md` regulatory layer) | **DORA · GDPR · Solvency II · EU AI Act · IDD · AML** — compliance-by-design is a gate | GDPR + AI-Act-tiering basics; (DORA is retrieva's own *product* domain, not its build burden) |
| AI posture | `ktayl-ai-copilot` — **governed, human-in-the-loop**, deterministic-rules-then-AI | **RAG is the product** — LiteLLM gateway + Langfuse eval are core, not add-ons |
| North-star metric | correctness · auditability · survives-an-incident | time-to-value · cost-per-request · retrieval quality |

> **Not the Terraform sizing profile.** `briques`/`plateforme`/`ai` (the `up.sh` arg) size the *cluster*
> and are **orthogonal** to this enterprise/startup *workload* axis (master-plan §Lifecycle). A startup app
> can run on a `plateforme` cluster; don't conflate them.

## How each rule bends per profile (the adaptation matrix)

🔴 full rigor · 🟡 scaled/lean · — mostly identical. "Identical" rules transfer unchanged — the profile only
moves the delivery-path dial already inside them.

| Rule | 🏢 Enterprise | 🚀 Startup |
|---|---|---|
| `clean-code.md` · `code-review.md` | — same floor; judgement practices held firm (mostly Path B/C) | — same floor; judgement held **lightly** on MVP code (mostly Path A/B) |
| `testing.md` · `qa-gate.md` | 🔴 full L0–L4 + tier-A layers + **mandatory live QA gate** before prod | 🟡 L0–L1 + **smoke the critical path** + **an eval** for the RAG; QA gate = targeted |
| `pre-commit.md` | 🔴 full hook set; judgement linters firm | 🟡 baseline + secrets + language linter always; heavy/slow hooks → CI only (keep the commit fast) |
| `twelve-factor.md` | 🔴 all twelve; #6/#9/#12 reviewed hard | 🟡 all twelve still apply (it's cloud-native) — just less ceremony proving them |
| `bmad.md` · `bmad-compliance.md` · `agile-execution.md` | 🔴 full chain (PRD→arch→SPEC→gate); **governance gate** on boundaries | 🟡 spec-first, often straight to `/bmad-spec`→build; PRD only when others must agree |
| `project-governance.md` (RACI/SA artefacts) | 🔴 full SA artefact set + SDD for a new domain | 🟡 a lean architecture note + the key ADRs; full SDD only for a real Path-C surface |
| `decision-records.md` (ADR + trade-offs) | 🔴 full ADR + framework mapping; auditable | 🟡 a **one-page** ADR — but Options + Trade-offs + Consequences are **never** skipped |
| `documentation.md` · `documentation-standard.md` | 🔴 full taxonomy, traceability matrix, compliance mapping | 🟡 README + key ADRs + the **eval report**; as-built map still a DoD gate |
| `reliability-and-gamedays.md` | 🔴 SLO register + Game Days + **DR drill (RTO/RPO)** | 🟡 modest SLOs + canary rollback; Game Days as capacity allows |
| `application-security.md` | 🔴 full depth — STRIDE, separation-of-duties, tamper-resistant audit, compliance | 🟡 baseline always (validate · authz-every-resource · rate-limit · secrets-in-KV · audit) + prompt-injection/doc-authz/token-budget for the RAG |
| `llmops.md` · `agent-evaluation.md` | 🟡 for `ktayl-ai-copilot` (governed) | 🔴 **core** — full per-product LLMOps + eval is the product's quality bar |
| `schema-erd.md` | 🔴 ERD + drift CI (schema-per-module) | 🔴 if it owns a schema (retrieva does) — same standard |
| `software-evaluation.md` | 🔴 full evaluate→score→security-review→ADR for any P0–P3/boundary tool | 🟡 need + adopt-vs-build + a one-line note for a dev utility |
| `tech-stack-selection.md` | Java/Spring-Modulith palette (see above) | Node/Next + Python-RAG palette |
| `evidence-and-proof.md` | 🔴 case studies = "I ran a regulated enterprise" | 🔴 case studies = "I shipped + measured an AI product" (both are portfolio) |
| `ai-native-engineering.md` · `agent-engineering-principles.md` · `agent-finops.md` · `codebase-exploration.md` · `reuse-first.md` · `cloud-ops.md` · `conventions.md` | — identical (behaviour + infra are profile-agnostic) | — identical |

## The Azure infra swap (applies to EVERY copied rule's *examples*)
Copied rules name minicloud infra; read every such mention through this map (authoritative detail in
`cloud-ops.md`):

| A copied rule says… | On this lab it is… |
|---|---|
| Harbor / ghcr | **ACR** |
| Kargo promotion | **Argo CD sync-on-apply** (no Kargo; promotion = a Git change Argo reconciles) |
| Vault → ESO | **Azure Key Vault → ESO** (runtime) · **Workload Identity** (pods, keyless) |
| Authentik SSO | **Entra ID** (lab) / Authentik (Contabo) — same env-agnostic image |
| Longhorn / CNPG-on-ThinkPads | **Azure managed disks** · CNPG-on-AKS or **Azure Postgres Flexible Server** |
| controller / `10.0.0.200` / Tailscale | **gone** — `az`/AKS/`azlab.kanmegne.com`/external-dns (`cloud-ops.md`) |
| `minicloud-platform-docs` central site | **`docs.kanmegne.com`** (this repo's `website/`) |

> Litmus for any task: **(1)** which profile — enterprise or startup? **(2)** which delivery path within it?
> **(3)** apply the infra swap. That is the whole adaptation; the discipline underneath is unchanged.

Related: `cloud-ops.md` (the live infra), `bmad-compliance.md` (the delivery paths this dials),
`architecture-strategy.md` (the enterprise monolith rule), `tech-stack-selection.md` (the two palettes),
and ADR-0003 (the hybrid architecture that defines both profiles).
