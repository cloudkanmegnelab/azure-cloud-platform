---
name: threat-model
description: Run a repeatable STRIDE threat-modelling pass on a service/feature/integration BEFORE building it, and turn the findings into engineering tasks with acceptance criteria. Use WHEN designing a new service / AI agent / HQ-API integration, at an architecture or security review, or when a change crosses a trust boundary (authn/authz, data model, new entry point). Produces the committed threat-model deliverable. Triggers on — threat model, STRIDE, trust boundary, risk register, security design, attack surface, security acceptance criteria, architecture review.
---

# threat-model — STRIDE, prioritised, turned into engineering tasks

The **HOW** for the threat-model required by `application-security.md` (the build standard) + the
`bmad-compliance.md` **security gate** (the process) + `project-governance.md` SA artefact #5 (the deliverable).
This skill makes it a *repeatable procedure that leaves a committed artifact*, not a one-off exercise.

> **The rule it serves:** every identified material threat → **a security control, an explicit accepted
> risk, or a decision to drop the risky functionality.** Nothing material is left un-decided.

**When (scale by path — `bmad-compliance.md`):** 🔴 any new service / major initiative / trust-boundary
change (Path C, and any boundary-crossing Path B). A one-line Path-A fix doesn't get a full model — apply
the relevant controls to the changed surface. **Re-run it when the architecture changes materially.**

## The 5 steps

**1 · Scope the system (before any STRIDE).** Name:
- **Assets** (what's worth protecting — e.g. invoices, customer PII, credentials, financial records),
- **Actors** (employees, admins, **technical/service accounts**, external systems),
- **Entry points** (APIs, mailboxes, file uploads, webhooks, LLM I/O),
- **Trust boundaries** (every transition between systems with different trust assumptions — draw them),
- **Dependencies** (DB, IdP = Entra/Authentik, HQ APIs, cloud/Key Vault).
Draw a **data-flow diagram** with the trust boundaries marked (Mermaid, or the `drawio-diagrams` skill).

**2 · Apply STRIDE per component + data flow.** For each, ask what could go wrong:
| STRIDE | Threat (example) | Typical control on this platform |
|---|---|---|
| **S**poofing | an unauthorised system impersonates the automation service | **Workload Identity** / Entra, mTLS |
| **T**ampering | an invoice amount is modified in flight | integrity checks + business validation |
| **R**epudiation | a user denies approving a payment | **audit trail** (append-only, attributable) |
| **I**nfo disclosure | one customer reads another's documents | **resource-level authz** + encryption + least privilege |
| **D**oS | a flood of files overwhelms the backend | **rate limits / bounded queues / concurrency caps** (`application-security.md` §3) |
| **E**levation of privilege | a standard user gains admin | **RBAC + server-side authz on every resource** |

**3 · Prioritise — `risk = likelihood × impact`** (1–5 each). For a regulated insurer, *impact* weighs
financial loss, confidentiality, **regulatory exposure** (DORA/GDPR), operational disruption, reputation.
Rank; focus effort on the high scores. (Use the org's approved methodology for a real production claim.)

**4 · Convert each material risk → an engineering task + a testable acceptance criterion.** This is what
makes it *real work*, not theatre:
| Risk | Engineering task | Acceptance criterion (→ a `qa-gate.md` test) |
|---|---|---|
| duplicate invoice processing | idempotency keys | the same invoice can't be injected twice |
| unauthorised document access | resource-level authz | an unauthorised user gets 403 / appropriate 404 |
| malicious XML | secure XML parse (no XXE) | external entities / dangerous payloads rejected |
| creds in code | ESO→Key Vault | no production secret in the repo (gitleaks clean) |
| HQ API unavailable | bounded retries + DLQ | no invoice silently lost (`application-security.md` §4) |
| unauthorised modification | audit logging | every change attributable to an identity |
Each task → a tracked issue (GitHub board); each acceptance criterion → a **security test** (`qa-gate.md`).

**5 · Integrate into the SDLC + record residual risk.** The model is a living doc: update it on material
architecture change. **Accepted risks are documented** (owner + revisit trigger — the `project-governance.md`
scope-boundary style), not silently dropped.

## Deliverables (what this leaves behind — the committed artifact)
Copy **`docs/templates/threat-model.md`** → `<repo>/docs/security/threat-model.md`, containing: the **DFD +
trust boundaries**, the **STRIDE table**, the **risk register** (scored), the **risk→task→acceptance-criterion**
backlog, **security test cases**, and the **accepted residual risks**. Small internal automation → one
Markdown doc; a critical app → a formal architecture + security review (the gate). It's **BC02/BC03** cert evidence.

## AI-specific threats (add these rows when an LLM is in the design)
- **Prompt injection** (treat prompts + retrieved docs + tool output as untrusted — `application-security.md` §1).
- **Over-broad agent identity** — the agent must act under **delegated** permissions, not a shared admin
  identity; **the LLM is never the authority that decides authorization** (deterministic controls are) —
  document-level authz + tool-level permissions + human approval for sensitive actions.
- **Data exfiltration via output** — validate + filter structured LLM output; default-deny egress.

Related: `application-security.md` (the build standard this implements), `bmad-compliance.md` (the security
gate + regulatory layer), `project-governance.md` (SA #5 + RACI), `qa-gate.md` (turn acceptance criteria into
tests), `decision-records.md` (the authn/authz choice → an ADR), `secure-api-review` skill (the per-endpoint pass).
