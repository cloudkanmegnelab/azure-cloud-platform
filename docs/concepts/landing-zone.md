---
title: Landing Zone
sidebar_position: 5
---

# Cloud landing zone - revision, tied to this repo's real code

> You already built one: **`terraform/foundation` is a lab-scale landing zone.** Read this, open that
> code, and you can explain the concept at any scale.

## One-sentence definition
A **landing zone** is the **pre-configured, secured, governed cloud environment you provision as code
*before* any workload** - identity, networking, security, governance, and cost controls - so
workloads "**land**" into ready-made guardrails instead of each team bootstrapping (and
misconfiguring) their own.

## Analogy - the airport (where the name literally comes from)

A landing zone is a whole **airport prepared before the planes arrive** - not just the runway. The
planes (workloads) *land* into it and operate safely because everything is already in place:

| Airport | Landing zone | In `foundation` |
|---|---|---|
| **Runway** | network + compute | VNet / subnet / NSG |
| **Control tower** | governance / rules | budgets + tags (+ Azure Policy at scale) |
| **Customs & security** | identity - who may enter | Entra + OIDC + Key Vault + RBAC (no secrets) |
| **Refuelling** | shared services | ACR (images) + Key Vault (secrets) |
| **Airport layout** | resource organization | resource groups + tag convention |
| **Airport budget** | cost control | budgets 20/25/30 |

"Land **without trouble**" = the **guardrails are already there** (secure / governed / compliant by
default) - the plane doesn't land on a vacant field and build its own customs. You build the airport
**once** → every plane benefits; you don't re-lay the runway per plane. And crucially: **the airport
is permanent, the planes (clusters) come and go** - which is exactly why `foundation` survives every
`destroy`.

*(Simpler alt: a **serviced plot of land** - roads, water, zoning already in - before you build houses.)*

## Where it is in this repo

`terraform/foundation` (permanent, own state) is the landing zone; the ephemeral AKS clusters land
into it.

```mermaid
graph TB
  subgraph LZ["Landing zone - terraform/foundation (PERMANENT)"]
    ID["Identity<br/>Entra group + GitHub OIDC + Workload Identity"]
    NET["Network<br/>VNet / subnet / NSG"]
    SEC["Security<br/>Key Vault (RBAC), no secrets in Git"]
    REG["Registry<br/>ACR"]
    GOV["Governance & cost<br/>budgets + tags + DNS zone"]
    STATE["Remote state<br/>Storage (tfstate)"]
  end
  subgraph EPH["Workloads that LAND (ephemeral - destroyed nightly)"]
    C1["AKS cluster: primary"]
    C2["AKS cluster: secondary"]
  end
  C1 -->|"inherit guardrails (subnet, ACR pull, KV via Workload Identity, DNS, budget)"| LZ
  C2 --> LZ
```

### Mapped to the CAF "design areas"
The industry framework (Microsoft Cloud Adoption Framework) defines a landing zone across design
areas. Your `foundation` hits them:

| CAF design area | In `foundation` |
|---|---|
| Identity & access | Entra `lab-admins` group + **GitHub OIDC federation** (zero-secret CI) + Workload Identity |
| Network topology & connectivity | VNet + subnet + NSG |
| Resource organization | the `rg-platform-*` resource groups + a consistent tag scheme |
| Governance & cost mgmt | **budgets** (20/25/30 + tokens), tag-scoped |
| Security | **Key Vault** (RBAC), no secrets in Git, local accounts off |
| Platform automation (IaC) | **everything as Terraform** + remote state |
| (workload prereq) | **ACR** · **DNS zone** |

## The scale ladder (size your answer to the question)
- **This repo (mini / single-subscription):** one `foundation` module - right for a lab/startup.
- **Enterprise - Azure Landing Zone ("ALZ Accelerator"):** a **management-group hierarchy**,
  **multiple subscriptions** (a *platform* landing zone for shared services + *application* landing
  zones per team), **Azure Policy at scale**, **hub-and-spoke** networking, centralized logging.
  Same concept, bigger blast radius - which is *why* the term exists: standardize all that **before**
  teams deploy.

## Why it matters (the "so what")
Consistency · security-by-default · fast onboarding (a new workload inherits guardrails on day one) ·
governance + cost control. The opposite is **"snowflake" subscriptions** each team sets up
differently - the thing landing zones exist to prevent.

## Interview framing (say this)
> "A landing zone is the **governed cloud foundation you provision as code before any workload** -
> identity, networking, security, policy, cost - so workloads land into a safe baseline rather than
> each team reinventing it. In my Azure project, `terraform/foundation` is a lab-scale landing zone:
> resource groups, VNet, ACR, Key Vault, Entra identity with **zero-secret OIDC**, DNS, and budgets,
> provisioned **once, permanently**; every ephemeral AKS cluster lands into it. At enterprise scale
> that's an **Azure Landing Zone** - management groups, multiple subscriptions, Azure Policy."

## Gaps - landing-zone concepts to also revise (not in this lab)
- **Management groups + subscription vending** (platform vs application landing zones).
- **Azure Policy / policy-as-code** guardrails at scale (deny/append/audit).
- **Hub-and-spoke** vs our single VNet; private endpoints, firewall/egress, DNS Private Resolver.
- **Centralized logging / SIEM** (we deliberately keep Log Analytics off for cost).
- The **ALZ Accelerator** (Bicep/Terraform) + **AVM** (Azure Verified Modules).

## Exercises

**Beginner.** List, from `terraform/foundation`, which resource satisfies each CAF design area
(identity / network / security / governance / automation). *Acceptance:* you can point at the file +
resource for each row of the table above.

**Intermediate.** Explain why `foundation` is a **separate Terraform state** from the clusters, in
landing-zone terms. *Acceptance:* you connect "permanent governed base" ↔ "blast-radius isolation"
(a workload `destroy` can't touch the landing zone).

**Advanced (design).** Sketch how you'd grow this single-subscription landing zone into an
enterprise **ALZ**: what moves to management-group scope, what becomes a *platform* vs *application*
landing zone, and where Azure Policy enforces the guardrails our tags/budgets approximate today.

<details>
<summary>Solution sketch (advanced)</summary>

A management-group hierarchy (e.g. `Platform` + `Landing Zones` groups); shared services (networking
hub, logging, ACR, Key Vault, identity) in a **platform** subscription; each team/app gets its own
**application landing zone** subscription vended with policy baked in; **Azure Policy** at the MG
level enforces region/SKU/tag/network rules (replacing our honor-system tags); hub-and-spoke peering
replaces the single VNet. Our `foundation` is the "platform landing zone" shrunk to one subscription.
</details>

## See also
[Azure identity](./azure-identity.md) · [Terraform](./terraform.md) · ADR-0002 (substrates) ·
ADR-0003 (architecture) · `terraform/foundation/README.md` · the
[build-from-zero playbook](../runbooks/build-from-zero.md).
