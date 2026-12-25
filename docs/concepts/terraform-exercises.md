---
title: Terraform Exercises
sidebar_position: 2
---

# Terraform exercises - self-test on this repo's code

Tied to [Terraform concepts](./terraform.md). **Do them in an isolated copy / a throwaway branch** -
none require `apply` (they're provable with `terraform fmt`/`validate`, so they're safe + free).
Solutions are at the **bottom** - don't peek first.

> Setup: work in a scratch copy. Verify with `terraform -chdir=terraform/<dir> validate`
> (`init -backend=false` once). No cloud credentials or apply needed.

---

## Beginner - add a typed variable + output (concepts §5)

**Task.** In `modules/aks`, add an input `enable_fallback_pool` is already there - instead add a
boolean `enable_azure_policy` (default `false`) and wire it to the cluster's
`azure_policy_enabled` argument. Expose a new output `oidc_issuer_url` is already there - add
`cluster_id` (the AKS resource id).

**Acceptance.**
- `terraform -chdir=terraform/clusters/primary validate` → "configuration is valid".
- `terraform fmt -check -recursive terraform/` is clean.
- The variable has `type`, `default`, and a `description`.

---

## Intermediate - add a `validation` block + a new workload identity (concepts §5, §7)

**Task A.** Add a `validation` block to `os_disk_size_gb` in `modules/aks/variables.tf` enforcing
30–64 GB (per ADR-0004). Make `validate` fail for `80`, pass for `48`.

**Task B.** Add a 5th workload identity `loki` (namespace `observability`, service_account `loki`,
needs **Key Vault**, not DNS) to the `local.workload_identities` map in `modules/aks/main.tf`.
Confirm the `for_each` resources (UAMI, federated credential, Key Vault role assignment) all pick it
up - and that it does **not** get a DNS role (the filtered `for` expression excludes it).

**Acceptance.**
- A `terraform console` / `validate` run rejects `os_disk_size_gb = 80` with your error message.
- `terraform plan` (or reading the graph) shows `azurerm_user_assigned_identity.wi["loki"]`,
  `azurerm_federated_identity_credential.wi["loki"]`, `azurerm_role_assignment.wi_key_vault["loki"]`
  - and **no** `wi_dns["loki"]`.

---

## Advanced - refactor safely + diagnose an injected failure (concepts §3, §7, §10)

**Task A (lifecycle).** The fallback/workload pools' node counts will be owned by the cluster
autoscaler at runtime. Add a `lifecycle { ignore_changes = [node_count] }` to the Spot pool so a
future `apply` doesn't fight the autoscaler. Explain in a comment why this matters (tie it to the
`selfHeal`-vs-autoscaler idea).

**Task B (moved).** You decide to rename the module instance from `module "aks"` to
`module "cluster"` in `clusters/primary/main.tf`. Do it **without** a destroy/recreate in the plan -
add the correct `moved {}` block.

**Task C (diagnose).** Someone changes the workload-identity `for_each` from a map to a **list**:
`for_each = [for k,v in local.workload_identities : k]`. `validate`/`plan` now errors. Explain the
error and fix it. (Hint: `for_each` wants a map or set of strings, and keys must be known.)

**Acceptance.**
- `terraform plan` on Task B shows a **move**, not `-/+ destroy and recreate`.
- Task C: you can state *why* a list breaks `for_each` and restore a valid map/set.

---

## Stretch (no solution given - prove it yourself)

Write a new `modules/keyvault` (Key Vault + RBAC + a diagnostic setting), extract the Key Vault out
of `foundation`, and wire `foundation` to call it. Prove `terraform validate` passes and `plan` shows
a **move** (not recreate) using `moved` blocks. This mirrors the `modules/README.md` roadmap.

---
---

# Solutions

<details>
<summary>Beginner solution</summary>

`modules/aks/variables.tf`:
```hcl
variable "enable_azure_policy" {
  type        = bool
  default     = false
  description = "Enable the Azure Policy add-on (Gatekeeper) on the cluster."
}
```
`modules/aks/main.tf` (in the cluster resource): `azure_policy_enabled = var.enable_azure_policy`.
`modules/aks/outputs.tf`:
```hcl
output "cluster_id" { value = azurerm_kubernetes_cluster.this.id }
```
</details>

<details>
<summary>Intermediate solution</summary>

**A** - `modules/aks/variables.tf`:
```hcl
variable "os_disk_size_gb" {
  type    = number
  default = 32
  validation {
    condition     = var.os_disk_size_gb >= 30 && var.os_disk_size_gb <= 64
    error_message = "os_disk_size_gb must be 30-64 (ADR-0004 cost lever)."
  }
}
```
**B** - add to the `local.workload_identities` map:
```hcl
loki = { namespace = "observability", service_account = "loki", key_vault = true, dns = false }
```
Because the UAMI/fed-cred use `for_each = local.workload_identities` they include `loki`; the Key
Vault role uses `{ for k, v in ... : k => v if v.key_vault }` so `loki` is in; the DNS role filters
`if v.dns` so `loki` is excluded. No other code changes.
</details>

<details>
<summary>Advanced solution</summary>

**A** - on `azurerm_kubernetes_cluster_node_pool.workload`:
```hcl
  lifecycle {
    ignore_changes = [node_count]   # the cluster autoscaler owns this at runtime; don't fight it
  }
```
**B** - in `clusters/primary/main.tf`, rename the block to `module "cluster"` and add:
```hcl
moved {
  from = module.aks
  to   = module.cluster
}
```
`plan` then reports the resources as *moved*, no destroy/recreate.

**C** - `for_each` accepts a **map** or a **set of strings**, not a list. A list like
`[for k,v in ... : k]` is an ordered sequence → Terraform errors ("for_each ... must be a map, or set
of strings"). Fix: `toset([for k, v in local.workload_identities : k])`, or just keep the original
map `local.workload_identities`. Keys must be known at plan time (can't derive from an unknown
resource attribute).
</details>
