---
title: Security Posture
sidebar_position: 1
description: How this lab is secured - identity-as-perimeter, keyless secrets, supply-chain + IaC gates, and the documented accepted-risks.
---

# Security posture

How the lab is secured, and - just as important - **what it deliberately accepts and why**. It is a
cost-capped, ephemeral, **no-PII** lab, so the posture is "identity is the perimeter + supply-chain gates +
documented, triggered accepted-risks," not production private-networking by default (see
[ADR-0007](../adr/0007-enterprise-grade-private-networking.md)).

## Identity is the perimeter

Endpoints are untrusted; access is gated at identity, not network.

- **Microsoft Entra ID** for humans (SSO + MFA); AKS **Entra-integrated RBAC** with **local accounts
  disabled** - the API requires a valid Entra token, never anonymous.
- **Workload Identity** for pods → Azure (Key Vault / DNS / ACR) **keyless**; a new OIDC issuer every
  cluster rebuild.
- **GitHub Actions OIDC federation** for CI → Azure - **no stored cloud secret**.

## Secrets - keyless, never in git

- Source of truth = **Azure Key Vault**; in-cluster delivery = **External Secrets Operator**.
- **No secret in git** - enforced two ways: the `guard-write` agent hook and **gitleaks** in pre-commit/CI.
- Only OIDC / Workload Identity / Key Vault - no long-lived keys in images or config.

## Supply chain & application security

- **Dependency integrity** - pin/lock everything; verify a new dep is real + maintained + licence-OK
  (anti-*slopsquatting*); vuln scan in CI.
- **IaC security** - **Trivy** config scan on every PR (the lab's "SAST" equivalent; app-code SAST/axe live
  in the app repos).
- The **build standard** - input validation at the boundary, authz on every resource, rate-limiting,
  resilience, audit → [`application-security.md`](https://github.com/cloudkanmegnelab/azure-cloud-platform/blob/main/.claude/rules/application-security.md); threat modelling via the `threat-model` skill + [template](../templates/threat-model.md).
- The **AI rule** - the LLM is never the authority that decides authorization; agents act under delegated, least-privilege identity.

## The IaC security gate - findings & stance

Trivy runs in **observe mode** (non-blocking while baselining). The baseline surfaced **3 CRITICAL**
network-exposure findings, all the same class:

| Finding | Resource | Stance |
|---|---|---|
| AZU-0012 | tfstate Storage account - public network | **accepted** (default) / cleared in the `--private` variant |
| AZU-0013 | Key Vault - public network ACL | **accepted** (default) / cleared in the `--private` variant |
| AZU-0041 | AKS API - no authorized IP ranges | fixable cheaply (`authorized_ip_ranges`, Phase 1 shipped) |

These are **not blind-ignored** - they are a **documented accepted-risk** for the default lab (no PII,
ephemeral, €0-idle), with real compensating controls (Entra RBAC/MFA, OIDC, daily teardown) and a
**revisit trigger**: the full enterprise-grade **private-networking** hardening (private endpoints + deny +
authorized AKS + VNet runner) is designed and toggleable (`enable_private_networking`, default off) so it can
be **proven on demand, then destroyed** back to €0 - rather than billing 24/7 for a no-data lab. Full
rationale + the fix-vs-accept trade-offs: **[ADR-0007](../adr/0007-enterprise-grade-private-networking.md)**.

## Compliance mapping (when it applies)

The enterprise profile (`ktayl`) carries the regulated-insurer tail - DORA / GDPR / Solvency II / EU AI Act -
via the compliance-by-design discipline. The startup profile (`retrieva`) carries GDPR + AI-Act tiering for
its RAG. Neither holds real PII on this lab (synthetic only).

## Deliberate scope (accepted, not gaps)

No managed endpoints (BYOD / browser-first), no production private networking by default, no standalone
pentest - each an **accepted risk with a revisit trigger** (real data / production claim), not an oversight.

## Related
[Agent Factory](../engineering/agent-factory.md) · [ADR-0007 private networking](../adr/0007-enterprise-grade-private-networking.md) ·
[Cost & budget (ADR-0004)](../adr/0004-cost-and-budget-model.md) · [`application-security.md`](https://github.com/cloudkanmegnelab/azure-cloud-platform/blob/main/.claude/rules/application-security.md).
