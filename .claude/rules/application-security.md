# Application Security — secure-by-design, built in, not bolted on

The **build-time** security standard for every custom service (both profiles — `workload-profiles.md`).
It is distinct from, and points to, the layers that already exist:
- **`bmad-compliance.md`** = the security *gate/process* (STRIDE threat model, security review, compliance-by-design, AI-Act tiering) — *when* security is reviewed.
- **`workplace-architecture.md`** = the *platform identity* (SSO/Entra, least privilege, identity-is-the-perimeter) — the authn substrate.
- **`qa-gate.md`** = the *live test* (authz/input/robustness); **`code-review.md`** = the *review hunt*; **`reliability-and-gamedays.md`** = *DoS/availability under failure*.

**This file = how you BUILD it.** It is the always-on floor so security is in the architecture + acceptance
criteria, not added before deploy.

## The 6 questions every design must answer (security by design — the frame)
Ask these for every service/feature/PR; unanswered = not ready:
1. **Threat model** — what could go wrong? (STRIDE → the `bmad-compliance.md` gate / SA #5)
2. **Authentication** — who is making this request?
3. **Authorization** — is this identity allowed to do *this action on this resource*?
4. **Validation** — can I safely process the input?
5. **Resource protection** — can this request exhaust infra or run up cost?
6. **Accountability** — can I reconstruct who did what, after the fact?

## 1 · Never trust input — validate at the boundary (every external input)
*Untrusted* = HTTP bodies/params/headers, uploaded files, webhooks, **third-party API responses, and LLM
output** (treat model output as input too). Three distinct jobs — don't conflate:
| Job | Purpose |
|---|---|
| **Validation** | is the data *acceptable*? (reject a negative amount) |
| **Sanitization** | strip *unsafe content* (unsafe HTML from rich text) |
| **Escaping** | stop data being *interpreted as code* (render HTML as text) |

Rules:
- **Validate with a schema at the system boundary, before business logic/persistence** — Zod (TS), **Pydantic** (Python/FastAPI), Bean Validation (Java/Spring), `go-playground/validator` (Go). Strict/`.strict()` — reject unknown fields.
- **Parameterized queries / prepared statements only** — never string-build SQL; least-privilege DB role.
- **XSS**: context-aware output encoding + CSP; **CSRF** tokens on cookie-auth state changes.
- **Limit** request/body size, file types, and expensive operations (safe XML/JSON parsing — no XXE).
- Schema validation **does not** replace authorization, business rules, or injection prevention — layer them.

## 2 · AuthN / AuthZ — integrate the IdP, enforce authz on EVERY resource
- **Don't build auth from scratch.** Integrate **Entra** (lab) / **Authentik** (Contabo) — `authentik-app-onboarding` skill, `workplace-architecture.md`. Your job is correct integration + authz.
- **Authenticated ≠ authorized.** Enforce authorization on **every protected resource** — RBAC + **resource-level/ownership** checks (can *this* user touch *this* claim?), **least privilege**, and **separation of duties** for sensitive actions (approve-a-payment ≠ submit-it).
- **Pick the mechanism deliberately** (don't JWT-everything):

| Mechanism | Use for |
|---|---|
| Sessions + cookies | traditional web apps / internal portals |
| JWT access token | distributed APIs, mobile |
| **Opaque token** | centrally-revocable (needs server introspection — bearer ≠ stateless) |
| OAuth 2.0 | delegated access to third-party resources |
| OIDC | SSO / federated login |
| API key | identifying an API consumer |
| **Client credentials / Workload Identity** | machine-to-machine (on the lab: Azure Workload Identity, `cloud-ops.md`) |

- Protect sessions/tokens/secrets → Key Vault/ESO + Workload Identity (`cloud-ops.md`); never in git (gitleaks/`guard-write.py`).
- **Record the authn/authz choice in an ADR** (`decision-records.md`) — start from *who communicates with whom, under whose identity, at what trust level*, not from "JWT or sessions". When consuming a JWT, **validate signature + issuer + audience + expiry + scopes** — don't merely decode it.
- **AI agent identity:** an agent acts under **delegated** permissions (OAuth delegated / On-Behalf-Of), **never a shared admin identity**; **the LLM is NEVER the authority that decides authorization** — deterministic controls (RBAC + document-level/tool-level permissions + human approval for sensitive actions) decide, the agent just asks.

## 3 · Rate limiting & quotas — protect availability AND cost (architectural requirement)
Mandatory for any **exposed** API. Understand the trade-offs (not the impl):
| Algorithm | Trade-off / use |
|---|---|
| Fixed window | cheap; allows bursts at boundaries — basic quotas |
| Sliding window | fair; login protection |
| Token bucket | allows short bursts, caps sustained rate — public APIs / **AI services** |
| Leaky bucket | smooths bursts to a steady rate — background jobs / limited downstreams |

- **Client identification** — count by IP (anonymous) · user id (authed) · API key (external) · **tenant id** (multi-tenant); a mature app combines levels.
- **Distributed counters when horizontal** — an in-memory limiter is per-replica and leaks the quota; use **Redis atomic counters** so all replicas share one limit (this is the backend→distributed-systems step).
- **AI-specific (startup/RAG + `ktayl-ai-copilot`):** per-user + per-tenant request limits, **bounded concurrency**, **max output tokens**, and a **monthly token budget** — these are architectural requirements, not billing afterthoughts (ties to `agent-finops.md` cost-per-task + the AI-gateway/LiteLLM budget).

## 4 · Resilience when CONSUMING an external API (your app is a client too)
On a `429`/transient failure, **do not hammer-retry.** Use:
| Pattern | Solves |
|---|---|
| **Timeout** | a downstream that hangs |
| **Retry + exponential backoff + jitter** | a transient failure (bounded retries; **respect `Retry-After`**) |
| **Circuit breaker** | a downstream failing repeatedly |
| **Idempotency** (keys) | a retry causing a duplicate business op (`twelve-factor.md` #9) |
| **Dead-letter queue** | a background job that keeps failing |
| **Concurrency limit** | too many simultaneous calls overloading a dep |
**Never blindly retry a non-idempotent operation.** (The app's LLM-provider + HQ-API calls are the live cases.)

## 5 · Accountability — tamper-resistant audit, no secret leakage
- **Audit log** every security-relevant action (who · when · from where · which app · what · which resource) — append-only / tamper-evident for regulated flows (anti-repudiation).
- **Never log secrets/PII/tokens** (the `clean-code.md` + code-review "secret-in-log" hunt). Logs → stdout → Loki (`twelve-factor.md` #11).

## The backend security checklist (run on any new service / PR — the reusable artifact)
**Design:** identify assets/actors/trust-boundaries · STRIDE · security acceptance criteria.
**Identity:** right authn mechanism · authz on every resource · least privilege · protect sessions/tokens/secrets.
**App:** validate all external input · parameterized queries · XSS/CSRF where applicable · restrict file types + request size.
**Availability:** rate limits + quotas · timeouts + concurrency limits · handle 429/transient failures · **distributed counters when scaling**.
**Prod-readiness:** audit logs without leaking data · test unauthorized access + malicious input (`qa-gate.md`) · scan deps + secrets in CI (`twelve-factor.md` #2) · monitor security events + consumption.

## Scale by path + profile
- **Path A/E:** apply the relevant items to the changed surface (don't full-STRIDE a one-liner); the input-validation + authz + secrets floor still holds.
- **Path B/C / boundary change:** the full chain + the `bmad-compliance.md` **security gate**.
- 🏢 **Enterprise (ktayl):** full depth — STRIDE, separation-of-duties, tamper-resistant audit, compliance mapping (regulated). 🚀 **Startup (retrieva):** the baseline **always** (validate · authz-every-resource · rate-limit · secrets-in-KV · audit) + **prompt-injection defence · document-level authz · token budgets** for the RAG.

> **HOW → the `threat-model` skill** (the STRIDE workflow → risk-register → engineering tasks + the committed
> deliverable, template `docs/templates/threat-model.md`) + the `secure-api-review` skill (the per-endpoint
> pass) + `authentik-app-onboarding` (SSO/OIDC/M2M wiring) + `wire-vault-secret` / `cilium-netpol`.
> **Decision note (`decision-records.md`):** this codifies established best practice as the house standard —
> the rule file is the record (no ADR); the *authn choice per service* does get an ADR (§2).

Related: `bmad-compliance.md` (the gate + regulatory layer), `workplace-architecture.md` (identity/perimeter),
`qa-gate.md` (live test), `code-review.md` (the AI-security hunt), `reliability-and-gamedays.md` (DoS/availability),
`agent-finops.md` (AI cost controls), `twelve-factor.md` (config/secrets/deps/idempotency), `cloud-ops.md` (Entra/Key Vault/Workload Identity).
