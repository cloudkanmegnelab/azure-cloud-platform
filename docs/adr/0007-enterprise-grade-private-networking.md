# ADR 0007 — Enterprise-grade private networking (toggleable variant)

**Status:** Proposed · **Date:** 2026-12-24 · **Owner:** @KanmegneTabouguie

## Context
The Trivy IaC gate (ADR-0006, PR #2) surfaced **3 CRITICAL** findings — all the same class, "public network
access":

| File | Finding | Resource |
|---|---|---|
| `terraform/bootstrap/main.tf` | **AZU-0012** | tfstate **Storage account** allows public network access (no network rules) |
| `terraform/foundation/main.tf` | **AZU-0013** | **Key Vault** network ACL doesn't block public access |
| `terraform/modules/aks/main.tf` | **AZU-0041** | **AKS API server** not restricted to IP ranges |

A **regulated insurer fixes these in production** — they are baseline hardening and accepting them would fail
an audit. This lab's thesis, however, is **€0-when-idle / ≤€30-mo / destroy-don't-stop** (ADR-0004). The two
conflict: the real fix bills **24/7, permanently**.

**What the real fix costs here (grounded in the current IaC):**
- The design is **already VNet-based** (`vnet-lab` + `snet-aks-nodes`; AKS nodes in it; ESO reads KV via
  Workload Identity) → private endpoints are feasible.
- **KV private endpoint** — the cluster reads KV fine (in-VNet, via WI); **CI uses KV's ARM management plane,
  not the data plane → not broken.** Clean.
- **AKS `authorized_ip_ranges`** — cheap; needs a known runner/owner IP for CI to bootstrap ArgoCD.
- **Storage (tfstate backend) private** — **GitHub-hosted runners (public, dynamic IPs) cannot reach a
  private state backend.** This *forces* a **VNet self-hosted runner** (or NAT static egress). Unavoidable.
- **Cost:** 2 private endpoints (~€15/mo) + private DNS zones (cheap) + a small self-hosted runner VM
  (~€8/mo) = **~€23/mo billing 24/7** — it **breaks €0-when-idle** (these bill even with no cluster running).

## Options
1. **Accept all 3** (.trivyignore + accepted-risk). Honest for a no-data lab, but *not* a production posture;
   leaves the cheap AKS win unused.
2. **Permanent private networking** (always-on). True prod fidelity — but ~€23/mo 24/7 **kills €0-idle** and
   eats most of the budget for a *learning* lab with no data.
3. **Toggleable enterprise-grade variant** (`enable_private_networking`, **default off**) — recommended.
   Mirrors the `enable_oci_dr_node` pattern (`cloud-adoption.md`): build the *real* hardening, prove it in a
   session, capture evidence, destroy it back to €0-idle.

## Trade-offs
| Option | Prod fidelity | €0-idle | Cost | Portfolio evidence | Audit story |
|---|---|---|---|---|---|
| 1 Accept | ✗ | ✓ | €0 | weak | "accepted risk, no data" (defensible, not impressive) |
| 2 Permanent private | ✓✓ | ✗ (gone) | ~€23/mo 24/7 | strong | "production posture" (but over budget for a lab) |
| 3 **Toggleable variant** | ✓ (proven) | ✓ (default) | €0 idle / ~€23 during a session | **strong** | "default lab accepts w/ controls; I built + demonstrated the private posture on demand" |

## Decision (proposed — needs owner confirm on the one open question)
**Option 3.** Implement the full enterprise-grade private networking **behind `enable_private_networking`
(default `false`)**, so:
- **Default session (off):** public endpoints; the 3 findings are **accepted** (no PII, €0-idle) — a
  documented determination (a `.trivyignore` with reasons + this ADR), revisit trigger = "real data arrives".
- **`--private` hardening session (on):** adds **private endpoints for storage + KV** (`default_action=Deny`,
  `public_network_access_enabled=false`, storage `shared_access_key_enabled=false` → Entra-only), the
  **private DNS zones** (`privatelink.blob.core.windows.net`, `privatelink.vaultcore.azure.net`) linked to
  `vnet-lab`, **AKS `authorized_ip_ranges`** (owner-IP + runner-IP), KV **`purge_protection_enabled=true`**,
  and a **VNet self-hosted GitHub runner** (small VM in a dedicated subnet) so CI can reach the private
  backend + API. This **clears AZU-0012/0013/0041 for real** → proof captured (scan clean + screenshots) →
  `down.sh` tears it down.

**The one open decision for the owner (this is why the ADR is `Proposed`):**
> **Toggleable variant (3, recommended) vs permanent private (2)?** If you ever put *real* data on this lab,
> flip to permanent. Until then, toggleable preserves €0-idle *and* gives the portfolio evidence.

## Consequences
- **Good:** real production-grade hardening, demonstrable + documented (BC03 cert / portfolio: "private AKS +
  private endpoints + VNet CI"); the findings are *cleared* when it matters, *accepted* (documented) otherwise.
- **Cost/complexity:** a new component to operate (self-hosted runner); private DNS; CI workflows must route
  the private-touching jobs to the self-hosted runner when the flag is on; `enable_private_networking` wiring
  across bootstrap/foundation/aks; ~€23/mo *while a `--private` session runs* (not idle).
- **Phasing (implementation plan):**
  1. **AKS `authorized_ip_ranges`** (foundation/aks, flag-gated) — the cheapest real clear of AZU-0041.
  2. **KV**: `purge_protection_enabled=true` (always) + private endpoint + deny-public (flag-gated) → AZU-0013.
  3. **Storage**: `shared_access_key_enabled=false` + private endpoint + deny-public (flag-gated) → AZU-0012.
  4. **VNet self-hosted runner** + CI routing (flag-gated) — unblocks the private storage backend for CI.
  5. Prove: run a `--private` session, `trivy config` clean, capture evidence; then `down.sh`.

## Alternatives
- **Accept all (1)** — rejected as the *only* answer: under-hardens, no prod story. (Still the *default-mode*
  posture, documented.)
- **Permanent private (2)** — rejected as default: kills €0-idle for a no-data lab. Adopt it the day real data
  lands (the revisit trigger).
- **Azure Bastion for AKS** — rejected: ~€140/mo alone blows the budget; `authorized_ip_ranges` + the VNet
  runner achieve the same access control far cheaper.

## Related
ADR-0006 (the Trivy gate that found these) · ADR-0004 (cost/€0-idle) · ADR-0003 (VNet/AKS) ·
`.claude/rules/application-security.md` · `cloud-adoption.md` (the `enable_oci_dr_node` ephemeral-capability
pattern + the need-first gate) · `decision-records.md`.
