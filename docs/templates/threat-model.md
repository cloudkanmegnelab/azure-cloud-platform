# Threat Model — <service / feature name>

**Status:** Draft | Reviewed | Accepted · **Date:** <YYYY-MM-DD> · **Owner:** <@handle> ·
**Profile:** 🏢 Enterprise | 🚀 Startup · **Delivery path:** B | C

> Produced via the `threat-model` skill; implements `application-security.md` + the `bmad-compliance.md`
> security gate. **Living doc — update on material architecture change.** Rule: every material threat →
> a control, an accepted risk, or drop the functionality.

## 1 · Scope
- **Assets:** <invoices · customer PII · credentials · financial records · …>
- **Actors:** <employees · admins · service/technical accounts · external systems>
- **Entry points:** <APIs · mailbox · file upload · webhooks · LLM I/O>
- **Trust boundaries:** <boundary 1 · boundary 2 …>
- **Dependencies:** <DB · IdP (Entra/Authentik) · HQ API · Key Vault · LLM provider>

### Data-flow diagram (mark the trust boundaries)
```mermaid
flowchart LR
  actor["Employee / external system"] -->|TRUST BOUNDARY| api["API / ingestion"]
  api --> app["Backend (authn · validation · business rules · audit)"]
  app --> db[("Database")]
  app -->|TRUST BOUNDARY| hq["Headquarters API"]
```

## 2 · STRIDE (per component / data flow)
| STRIDE | Threat (this system) | Mitigation / control | Status |
|---|---|---|---|
| Spoofing | | | |
| Tampering | | | |
| Repudiation | | | |
| Information disclosure | | | |
| Denial of service | | | |
| Elevation of privilege | | | |
| *(AI)* Prompt injection / over-broad agent / output exfiltration | | | |

## 3 · Risk register (`risk = likelihood × impact`, 1–5 each)
| # | Risk | Likelihood | Impact | Score | Priority |
|---|---|---|---|---|---|
| R1 | | | | | |
| R2 | | | | | |

> Impact for a regulated insurer weighs: financial loss · confidentiality · **regulatory exposure
> (DORA/GDPR)** · operational disruption · reputation.

## 4 · Mitigation backlog — risk → engineering task → acceptance criterion
| Risk | Engineering task (→ board issue) | Acceptance criterion (→ a `qa-gate.md` test) |
|---|---|---|
| R1 | | |
| R2 | | |

## 5 · Security test cases (from the acceptance criteria above)
- [ ] <unauthorised user → 403/404>
- [ ] <malformed/oversized input → 4xx, no 5xx>
- [ ] <replay / duplicate → idempotent, no double side-effect>
- [ ] <rate limit / quota enforced>
- [ ] <audit entry written + attributable, no secret leaked>

## 6 · Accepted residual risks (documented, not silent)
| Risk | Why accepted | Compensating control | Owner | Revisit trigger |
|---|---|---|---|---|
| | | | | |

## 7 · Decisions
- Authentication/authorization choice → **ADR** (`decision-records.md`): <link to docs/adr/NNNN>.
- Related: PRD / architecture / security-gate sign-off.
