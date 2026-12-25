---
sidebar_position: 11
---

# Reuse Playbook - lift this for future projects, tasks & jobs

The whole point: this lab is a **reusable template + a set of patterns you can explain in interviews**.
Here's how to replicate it and what to say about it.

## The portable patterns (what actually transfers)

| Pattern | One-line pitch | Where it lives |
|---|---|---|
| **Ephemeral IaC ("destroy, don't stop")** | FinOps by deletion - €0 when idle, rebuilt on demand | `scripts/up|down`, `nightly-destroy` |
| **Permanent / ephemeral state split** | foundation survives; clusters are disposable; separate tfstate so a destroy can't nuke the base | `terraform/foundation` vs `terraform/clusters/*` |
| **Reusable module library** | one `modules/aks`, consumed by N clusters with different sizing | `terraform/modules/` |
| **Zero-secret CI (OIDC federation)** | GitHub Actions → Azure with no stored secret | `foundation` GitHub OIDC + `azure/login@v2` |
| **Workload Identity, per-cluster** | pods → Key Vault/DNS keyless; recreated each apply (new OIDC issuer) | `modules/aks` |
| **GitOps app-of-apps** | cluster reconciles itself from Git each morning | `platform/` + `gitops/` |
| **Daily-rebuild seams** | external-dns + wildcard-cert-from-Key-Vault + data seed/restore make ephemeral feel permanent | ADR-0003 |
| **Two-budget FinOps** | infra vs tokens, tag-scoped, alerts that only warn (destroy is the guard) | ADR-0004 |
| **Docs-as-code** | plan/ADRs/runbooks in Git, rendered to a site | `docs/` + `website/` |

> **Full step-by-step (copy-paste, company-agnostic):** [Reproduction Playbook - build it from zero](./runbooks/build-from-zero.md). The checklist below is the quick version.

## Replicate for a new project (~1 hour)
1. Copy `terraform/{bootstrap,foundation,modules}` + `scripts/` + `docs/` skeleton.
2. Rename the repo + update the OIDC `github_repo` subject in `foundation`.
3. Set new globally-unique names (SA, ACR, Key Vault) + a new DNS zone.
4. Keep `modules/aks` as-is; adjust profiles for the new sizing.
5. `bootstrap` → `foundation` → wire OIDC repo vars → first `up.sh`.
6. Point Argo CD at the new repo's `gitops/`.

## Revise the tech itself
Hands-on concept revision tied to this repo's real code, each with an interview angle + exercises -
see the [concepts index](./concepts/index.md): [Terraform](./concepts/terraform.md)
([exercises](./concepts/terraform-exercises.md)) · [Azure identity](./concepts/azure-identity.md) ·
[AKS](./concepts/aks.md). (Kubernetes-workloads / GitOps-Argo tracks arrive when S5–S7 build the
real manifests.)

## Interview talking points (the "why", not just the "what")
- **"How do you control cloud cost in a lab?"** → ephemeral-by-default + destroy-not-stop + tag-scoped budgets + orphan sweep; the budget *alert* is not the control, the *teardown* is.
- **"How do you handle secrets in CI?"** → none stored - GitHub OIDC federation exchanged for an Azure token; pods use Workload Identity to Key Vault.
- **"Why split foundation from clusters?"** → lifecycle + blast radius: separate tfstate means `destroy` on a cluster can't touch the registry/DNS/state.
- **"How does an ephemeral cluster keep DNS/TLS/data?"** → external-dns to a permanent zone, a wildcard cert restored from Key Vault before cert-manager starts, data dumped before destroy and restored on bootstrap.
- **"Monolith or microservices?"** → forcing-function test: extract a service only for runtime/load/boundary/cadence/isolation/data-ownership reasons, each with an ADR - otherwise a module. (ktayl-core + Go/Python/C# carve-outs.)
- **"Spot nodes in 'production'?"** → workloads tolerate the spot taint; an on-demand fallback (autoscaler priority expander prefers Spot); platform stays on an on-demand pool.

## Where this maps to roles
See [role-competency-matrix](./role-competency-matrix.md) - each pattern above is evidence for
SWE/PE/DO/SRE/CSA/AIE. The live docs site + the repo are the portfolio link.
