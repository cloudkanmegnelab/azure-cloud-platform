---
title: Terraform Concepts (revision)
sidebar_position: 1
---

# Terraform concepts - revision, tied to this repo's real code

> **How to use this for a job/interview:** read a concept → open the **cited file** in `terraform/`
> → see it in context → do the matching [exercise](./terraform-exercises.md). Every "where" below is
> real code in this repo (`[verified]`). The honest **Gaps** section lists concepts interviews love
> that this repo doesn't use *yet* - study those too.

## Map at a glance

| Concept | Where in this repo |
|---|---|
| `terraform{}` block, `required_version` | every `versions.tf` |
| `required_providers` + version constraints (`~>`) | every `versions.tf` |
| Provider config (`features{}`, `subscription_id`) | `bootstrap/`, `foundation/`, `clusters/primary/versions.tf` |
| Multiple providers (`azurerm` + `azuread`) | `foundation/versions.tf` |
| Provider inheritance (module has none) | `modules/aks/versions.tf` |
| Backends + remote state (`backend "azurerm"`) | `foundation/`, `clusters/primary/versions.tf` |
| Partial backend config (`-backend-config`) | foundation/primary READMEs, `scripts/up.sh` |
| State separation (3 states) | `bootstrap` / `foundation` / each cluster |
| Modules (`module{}`, `source`, in/out) | `clusters/primary/main.tf` → `modules/aks` |
| Input variables (typed, default, description) | every `variables.tf` |
| Outputs (cross-module + cross-state) | every `outputs.tf` |
| Local values (`locals{}`) | `foundation/`, `modules/aks/`, `clusters/primary/main.tf` |
| Data sources | `azurerm_client_config` (foundation), `terraform_remote_state` (primary) |
| `count` (conditional resource) | `modules/aks/main.tf` workload/fallback pools |
| `for_each` (+ filtered `for` expression) | `modules/aks/main.tf` workload identities |
| `dynamic` blocks | `foundation/main.tf` budget notifications |
| Splat/index, interpolation, conditionals | throughout |
| Implicit dependency graph (DAG) | throughout (resource references) |
| Tagging as an ops contract (`layer=ephemeral`) | all RGs; checked by `scripts/down.sh` |

---

## 1. Project skeleton - the `terraform{}` block & providers

**What.** Every root/module starts with a `terraform{}` block declaring the required Terraform
version and the providers it needs (name, source, version constraint). A **provider** is the plugin
that talks to an API (Azure, AWS, GitHub…).

**Where.** `terraform/*/versions.tf`:
```hcl
terraform {
  required_version = ">= 1.5.0"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
    azuread = { source = "hashicorp/azuread", version = "~> 3.0" }  # foundation only
  }
}
provider "azurerm" {
  features {}                       # mandatory empty block for azurerm
  subscription_id = var.subscription_id   # required in azurerm v4
}
```

**Why.** Pinning (`~> 4.0` = ">= 4.0, < 5.0") makes builds reproducible and stops a surprise major
upgrade (azurerm 4→5 renames args - we already hit `enable_rbac_authorization` → `rbac_authorization_enabled`).
`foundation` needs **two** providers because Entra (app registration, groups) is the `azuread` API,
distinct from the `azurerm` resource-management API.

**Interview angle.** *"How do you keep Terraform runs reproducible?"* → version-pin providers +
`required_version` + commit a `.terraform.lock.hcl`. *"Why two providers in one config?"* → different
Azure control planes (ARM vs Entra/Graph).

---

## 2. Provider inheritance - why `modules/aks` has no `provider` block

**What.** A **child module never configures a provider**; it only declares `required_providers` and
inherits the configured provider from the calling root.

**Where.** `modules/aks/versions.tf` has `required_providers` but **no** `provider "azurerm" {}`
block - `clusters/primary` configures azurerm and passes it in implicitly.

**Why.** A module that configured its own provider couldn't be reused across subscriptions/tenants
and breaks `for_each`/aliased-provider patterns. Modules describe *resources*, roots describe
*connections*.

**Interview angle.** *"Where do provider credentials go - in the module?"* → **No.** Root configures
the provider; the module inherits. This is a classic "did they really write modules" check.

---

## 3. State & backends - the heart of Terraform

**What.** Terraform records what it created in **state**. A **remote backend** stores that state off
your laptop (here: Azure Blob) with **locking** so two applies can't corrupt it.

**Where.**
- `bootstrap/versions.tf` - **local** state *on purpose*: it creates the Storage Account that every
  other config will use as its backend (chicken-and-egg: it can't store state in the thing it builds).
- `foundation/versions.tf` + `clusters/primary/versions.tf` - `backend "azurerm" {}` **partial
  config**; the SA/container/key are supplied at `init` via `-backend-config=...` (see the READMEs and
  `scripts/up.sh`). The key differs per config: `foundation.tfstate`, `primary.tfstate`.

**Why - state SEPARATION is a deliberate design (ADR-0003):** three independent states
(`bootstrap` / `foundation` / each cluster). `terraform destroy` on a cluster physically cannot touch
the foundation's ACR/Key Vault/DNS, because they're in a different state file. Blast radius = one
state.

**Why partial config:** the backend block can't use variables, and the SA name isn't known until
`bootstrap` runs - so we keep it out of code and pass it at `init`. Also keeps env-specifics out of Git.

**Interview angle.** *"Why remote state?"* → team collaboration, locking, no secrets-in-state on a
laptop, durability. *"How do you limit blast radius?"* → split state by lifecycle/ownership, exactly
this bootstrap/foundation/clusters split. *"Why is your bootstrap state local?"* → it provisions the
backend itself.

---

## 4. Modules - write once, render many

**What.** A **module** is a reusable package of resources with typed **inputs** (variables) and
**outputs**. The root *calls* it with `module "name" { source = ... }`.

**Where.** `clusters/primary/main.tf`:
```hcl
module "aks" {
  source               = "../../modules/aks"
  cluster_name         = var.cluster_name
  nodes_subnet_id      = local.f.nodes_subnet_id   # from foundation remote state
  enable_workload_pool = var.enable_workload_pool
  # ...
}
output "get_credentials" { value = module.aks.get_credentials }   # consume a module output
```
The module itself is `modules/aks/{variables,main,outputs}.tf`.

**Why.** One definition renders `primary`, `secondary`, and any future cluster - only the inputs
differ (the three `profiles/*.tfvars`). No copy-paste drift.

**Interview angle.** *"When do you extract a module?"* → when the same resource set is instantiated
more than once with varying inputs (our clusters), or to enforce a standard. Note the honest line in
`modules/README.md`: `foundation` is left flat on purpose (applied once) - **don't modularize
speculatively**.

---

## 5. Variables, outputs, locals

**What.**
- **Variables** = typed inputs (`type`, `default`, `description`, optionally `validation`/`sensitive`).
- **Outputs** = values a config exposes to callers / other states / the CLI.
- **Locals** = named expressions computed once, reused (DRY).

**Where.**
- Variables: every `variables.tf` - `type = string|number|bool|list(string)|map(string)`,
  `default`, `description`.
- Outputs: every `outputs.tf` - e.g. `modules/aks` exposes `get_credentials` (a ready-to-run
  `az aks get-credentials …` string) and `workload_identity_client_ids` (a **map** output).
- Locals: `foundation/main.tf` (`infra_tags`, `token_tags`), `modules/aks/main.tf`
  (`workload_identities` map), `clusters/primary/main.tf` (`f = data.terraform_remote_state.foundation.outputs`).

**Why.** `local.f` aliases the remote-state outputs so the module call reads cleanly. `local.*_tags`
defines the tag set once. The `get_credentials` output turns a multi-arg command into one copy-paste.

**Interview angle.** *"variable vs local?"* → variable = **input you pass in**; local = **computed
inside**, not overridable. *"How do callers consume module results?"* → `module.<name>.<output>`.

---

## 6. Data sources - read, don't create

**What.** A `data` block **reads** existing information instead of creating a resource.

**Where.**
- `data "azurerm_client_config" "current"` (`foundation/main.tf`) → the current tenant id, used for
  Key Vault + Entra RBAC without hardcoding a GUID.
- `data "terraform_remote_state" "foundation"` (`clusters/primary/main.tf`) → reads the **foundation's
  outputs** (subnet id, ACR id, Key Vault id, DNS zone id, admin group id) across state files.

**Why.** `terraform_remote_state` is how one state consumes another's outputs - the clean seam
between the permanent foundation and the ephemeral clusters.

**Interview angle.** *"How does a cluster get the subnet the foundation made, if they're separate
states?"* → `terraform_remote_state` data source. (Alternative: pass values as vars, or look them up
with azurerm data sources - mention the trade-off: remote_state couples to outputs, azurerm data
sources couple to names.)

---

## 7. Meta-arguments & expressions (the "do they really know HCL" bits)

### `count` - conditional creation
`modules/aks/main.tf`: `count = var.enable_workload_pool ? 1 : 0` creates the Spot pool **only** when
enabled (same for the fallback pool). Resource then addressed as `[0]`.

### `for_each` - one resource per map entry
`modules/aks/main.tf` creates a UAMI + federated credential per workload identity:
```hcl
resource "azurerm_user_assigned_identity" "wi" {
  for_each = local.workload_identities         # map: eso/app/cert_manager/external_dns
  name     = "uami-${var.cluster_name}-${each.key}"
}
```
…and role assignments use a **filtered `for` expression**:
```hcl
for_each = { for k, v in local.workload_identities : k => v if v.key_vault }
```

**`count` vs `for_each` (classic interview):** `count` = a *list* indexed by number → removing a
middle item re-indexes everything (destroy/recreate churn). `for_each` = a *map/set* keyed by a
stable string → add/remove one key without disturbing the rest. **Use `for_each` for sets of similar
things; `count` for a simple on/off toggle** - exactly how this repo uses them.

### `dynamic` blocks - generate repeated nested blocks
`foundation/main.tf` budget: a `dynamic "notification"` loops a map to emit the 20/25/30 % alert
blocks without copy-paste.

### Other expressions in use
- **Conditional** `? :` (the `count` toggles).
- **Splat/index** `azurerm_kubernetes_cluster.this.kubelet_identity[0].object_id`.
- **Interpolation** `"/subscriptions/${var.subscription_id}"`, `"uami-${var.cluster_name}-${each.key}"`.
- **Implicit dependency graph:** we never wrote `depends_on` - referencing `azurerm_subnet.nodes.id`
  from the NSG association *is* the dependency; Terraform builds the DAG and orders the apply.

**Interview angle.** Be ready to explain **why `for_each` over `count`** for the identities, and what
a `dynamic` block is for (nested repeated blocks like `notification`, `ingress`, `setting`).

---

## 8. Tagging as an ops contract

**What/where.** Every RG carries `tags = { project, layer, managed, ... }`. The cluster RG is tagged
`layer = "ephemeral"` (`modules/aks/main.tf`), and `scripts/down.sh` **refuses to destroy** any RG
not carrying that tag.

**Why.** Tags aren't just metadata here - they're a **safety interlock** (teardown guard) **and** the
**budget scope** (the infra budget filters `project = azure-cloud-platform`; the token RG is tagged
differently so it's excluded). IaC + FinOps + safety in one convention.

**Interview angle.** *"How do you stop automation from nuking the wrong thing?"* → a tag invariant the
destroy path checks - cheap, declarative, auditable.

---

## 9. The CLI workflow (what the scripts actually run)

| Command | Purpose | Where we use it |
|---|---|---|
| `terraform init [-backend-config=…] [-backend=false]` | download providers/modules, wire backend | `scripts/up.sh`; validation used `-backend=false` |
| `terraform fmt -recursive [-check]` | canonical formatting | verification step |
| `terraform validate` | static correctness (no cloud calls) | verification step |
| `terraform plan -var-file=profiles/<p>.tfvars` | preview changes | foundation review |
| `terraform apply -auto-approve -var-file=…` | make it so | `scripts/up.sh` |
| `terraform destroy -var-file=…` | tear down | `scripts/down.sh` |
| `terraform output -raw <name>` | read an output for scripting | `up.sh`/`down.sh` (`get_credentials`, `resource_group`) |
| `terraform -chdir=<dir> …` | run against another dir | our validation loop |

**Interview angle.** Know the **plan → apply** gate (never `apply` blind), what `validate` does *not*
do (no cloud calls, no state), and why `-var-file` keeps one module serving many environments.

---

## 10. Gaps - concepts interviews ask about that this repo doesn't use *yet*

Honest list (study these; several are [exercises](./terraform-exercises.md)):

- **`validation` blocks** on variables (e.g. constrain `os_disk_size_gb` to 30–64) - `[untested here]`.
- **`lifecycle`** - `ignore_changes` (e.g. node counts an autoscaler owns), `prevent_destroy`
  (protect the foundation), `create_before_destroy`.
- **`moved` blocks** - refactor without destroy/recreate (we *renamed/moved* the cluster dir by hand +
  `rm`; a `moved` block is the in-code way).
- **Workspaces** - we chose **separate state files/dirs** instead; be able to argue that trade-off.
- **`terraform import`** - adopting existing resources.
- **`sensitive = true`** outputs/vars - marking secrets so they don't print.
- **`templatefile()` / `jsonencode()`** - rendering config.
- **`provisioner` / `null_resource` / `terraform_data`** - last-resort imperative hooks (and why to
  avoid them).
- **Provider `alias`** - multiple regions/subscriptions in one config.

---

## See also
- The code: `terraform/{bootstrap,foundation,modules/aks,clusters/primary}` + each dir's `README.md`.
- [Terraform exercises](./terraform-exercises.md) - beginner → advanced, solutions at the bottom.
- Architecture rationale: [ADR-0003](../adr/0003-hybrid-aks-architecture.md) · cost: [ADR-0004](../adr/0004-cost-and-budget-model.md).
- Reuse + interview framing: [reuse-playbook](../reuse-playbook.md).
