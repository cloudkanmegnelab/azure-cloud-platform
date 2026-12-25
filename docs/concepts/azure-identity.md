---
title: Azure Identity Concepts
sidebar_position: 3
---

# Azure identity - revision, tied to this repo's real code

> Identity is the backbone of every role you're targeting (CSA/PE/SRE/SWE). This repo uses **no stored
> secrets** - CI and pods both authenticate by **federation**. Read a concept → open the cited file.
> For the HCL mechanics themselves, see [Terraform concepts](./terraform.md) (not repeated here).

## Map at a glance

| Concept | Where in this repo |
|---|---|
| Entra ID vs ARM (two control planes) | `foundation` uses `azuread` **and** `azurerm` providers |
| App registration + service principal | `foundation/main.tf` - `azuread_application.github` + `azuread_service_principal.github` |
| **Workload Identity Federation (OIDC)** - CI | `foundation/main.tf` - `azuread_application_federated_identity_credential` (main + PR) |
| **Workload Identity Federation (OIDC)** - pods | `modules/aks/main.tf` - `azurerm_federated_identity_credential.wi` |
| User-assigned managed identities | `modules/aks/main.tf` - `azurerm_user_assigned_identity.wi` (eso/app/cert-manager/external-dns) |
| System-assigned + kubelet identity | `modules/aks/main.tf` - cluster `identity{}` + `kubelet_identity[0]` |
| RBAC role assignments (scope + role + principal) | `foundation` (Contributor, UAA) + `modules/aks` (Secrets User, DNS Contributor, AcrPull) |
| AAD-integrated cluster RBAC, local accounts off | `modules/aks/main.tf` - `azure_active_directory_role_based_access_control` + `local_account_disabled` |
| Key Vault RBAC (not access policies) | `foundation/main.tf` - `rbac_authorization_enabled = true` |
| Tenant lookup (no hardcoded GUID) | `foundation/main.tf` - `data.azurerm_client_config.current.tenant_id` |

---

## 1. Entra ID vs ARM - two planes, two providers

**What.** **Microsoft Entra ID** (ex-Azure AD) is the identity directory (users, groups, app
registrations, service principals). **Azure Resource Manager (ARM)** is the resource control plane
(RGs, VMs, AKS…). They're different APIs.

**Where.** `foundation` configures **both** providers: `azuread` (Entra/Graph - the group + app
registration) and `azurerm` (ARM - RGs, role assignments, etc.).

**Interview angle.** *"What's the difference between Azure AD and a subscription?"* → directory
(tenant, identities) vs billing/resource boundary (subscription). A **role assignment** is the bridge:
it grants an Entra **principal** rights on an ARM **scope**.

## 2. App registration vs service principal vs managed identity

**What.**
- **App registration** = the global definition of an application identity (in the tenant).
- **Service principal** = the local instance of that app in a tenant you grant access to.
- **Managed identity** = an Azure-managed service principal with **no credentials you handle**
  (system-assigned = tied to one resource's lifecycle; user-assigned = standalone, reusable).

**Where.**
- `foundation` → `azuread_application.github` (registration) + `azuread_service_principal.github` (SP)
  = the **CI identity**.
- `modules/aks` → `azurerm_user_assigned_identity.wi` (4 UAMIs for workloads) + the cluster's
  `identity { type = "SystemAssigned" }` + the `kubelet_identity`.

**Interview angle.** *"App registration vs managed identity - when each?"* → managed identity when the
workload **runs in Azure** (no secret to manage). App registration + federation for an **external**
workload (GitHub Actions). *"system- vs user-assigned?"* → user-assigned survives the resource and is
reusable across pods; system-assigned is 1:1 with its resource.

## 3. Workload Identity Federation - the "no secrets" core

**What.** A **federated credential** establishes trust between an **external OIDC issuer** and an
Azure identity, so an external token is **exchanged** for an Azure token - replacing a stored client
secret. Trust is pinned by `issuer` + `subject` + `audience`.

**Where - two uses:**

**(a) CI → Azure** (`foundation/main.tf`):
```hcl
resource "azuread_application_federated_identity_credential" "main" {
  issuer  = "https://token.actions.githubusercontent.com"
  subject = "repo:${var.github_repo}:ref:refs/heads/main"   # + a :pull_request one
  audiences = ["api://AzureADTokenExchange"]
}
```
GitHub Actions presents its OIDC token; Azure trusts it because issuer+subject match → `azure/login@v2`
gets an ARM token. **No `AZURE_CLIENT_SECRET` anywhere.**

**(b) Pods → Azure** (AKS Workload Identity, `modules/aks/main.tf`):
```hcl
resource "azurerm_federated_identity_credential" "wi" {
  parent_id = azurerm_user_assigned_identity.wi[each.key].id
  issuer    = azurerm_kubernetes_cluster.this.oidc_issuer_url     # the CLUSTER's OIDC issuer
  subject   = "system:serviceaccount:${each.value.namespace}:${each.value.service_account}"
}
```
A pod's **projected ServiceAccount token** is exchanged for an Azure token for that UAMI. The SA must
be annotated `azure.workload.identity/client-id = <uami client_id>` (output `workload_identity_client_ids`).
**A new cluster = a new `oidc_issuer_url`**, so these fed-creds are recreated every apply (why they
live in the module, not foundation).

**Interview angle (high value).** *"How do you authenticate CI/pods to the cloud without secrets?"* →
OIDC workload-identity federation: trust an external issuer + a specific subject, exchange tokens; no
long-lived secret to leak/rotate. Be able to name the three trust fields (issuer/subject/audience) and
the pod-side annotation + projected token.

## 4. RBAC - scope + role + principal

**What.** An **Azure role assignment** = {**scope** (where), **role** (what actions), **principal**
(who)}. Scope the role **as narrow as possible**.

**Where.**
- `foundation`: the CI SP gets **Contributor** (provision) + **User Access Administrator** (so it can
  *create role assignments* - needed because the cluster module assigns AcrPull/KV/DNS roles) at
  **subscription** scope.
- `modules/aks`: narrowly-scoped roles - **Key Vault Secrets User** on the Key Vault id,
  **DNS Zone Contributor** on the zone id, **AcrPull** on the ACR id (to the kubelet identity).

**Interview angle.** *"Why does your CI principal need User Access Administrator?"* → to create role
assignments (Microsoft.Authorization/roleAssignments/write) - Contributor alone can't. *"Least
privilege?"* → workload roles are scoped to the exact resource id, not the subscription. Mention
**custom roles** + **PIM** as the next step up (in the Gaps).

## 5. AAD-integrated cluster RBAC (identity is the perimeter)

**What.** The cluster trusts **Entra tokens** for authentication and **Azure RBAC** for authorization;
static local admin certs are disabled.

**Where.** `modules/aks/main.tf`: `local_account_disabled = true` +
`azure_active_directory_role_based_access_control { azure_rbac_enabled = true, admin_group_object_ids = [lab-admins] }`.
→ `az aks get-credentials` triggers an Entra device-code login; only members of the `lab-admins`
Entra group are cluster-admin.

**Interview angle.** *"How do you secure cluster access with no managed devices / no static kubeconfig?"*
→ disable local accounts, AAD-integrated RBAC, group-based admin - identity is the perimeter. This is
the AKS version of the BYOD/zero-trust posture.

## 6. Key Vault RBAC vs access policies

**What/where.** `foundation` sets `rbac_authorization_enabled = true` → access is granted by **role
assignments** (Key Vault Secrets User) instead of the legacy per-vault **access policies**.

**Interview angle.** *"RBAC or access policies for Key Vault?"* → RBAC: consistent with the rest of
Azure, supports PIM/custom roles, scoped per-secret possible; access policies are vault-local and
coarser. Trade-off: RBAC propagation can lag a few seconds.

---

## Deep dives (asked a lot)

### Managed identity vs Service principal (the #1 confusion)
Both are **non-human identities** in Entra. The difference is **who manages the credential**:
- **Service principal** (from an **app registration**): *you* create it and historically manage a
  **client secret/certificate** - a credential that can leak, expire, needs rotation. For **external**
  or cross-tenant apps. *Here:* the **GitHub Actions** identity is an app reg + SP - but with **no
  secret** (we federate via OIDC instead).
- **Managed identity**: Azure **creates and manages the credential for you** (nothing to store or
  rotate) - only for workloads **running in/through Azure**. Two kinds: **system-assigned** (1:1 with
  one resource's lifecycle) and **user-assigned** (standalone, reusable). *Here:* the cluster's
  `SystemAssigned` identity, the **kubelet identity** (AcrPull), and the **user-assigned** identities
  for eso/app/cert-manager/external-dns.
- **Rule of thumb:** in Azure → **managed identity**; external (GitHub) → **app reg + federation**.
  Either way, **avoid client secrets**.

### RBAC scopes (where a role applies)
A role assignment = **{ who (principal) · what (role) · where (scope) }**. **Scope** inherits
**downward**: `management group → subscription → resource group → resource`. Assign at the
**narrowest** scope that works.
- *Here:* CI SP = Contributor + User Access Administrator at **subscription** scope (broad - lab);
  workload roles are scoped to a **single resource** - *Key Vault Secrets User* on the **Key Vault
  id**, *DNS Zone Contributor* on the **zone id**, *AcrPull* on the **ACR id**. That contrast is the
  least-privilege lesson in one file.
- A **role** = a set of `actions`/`dataActions` (e.g. AcrPull = pull images). Built-in vs **custom**.

### What exactly is the "OIDC issuer"?
OIDC (OpenID Connect) = an identity layer on OAuth2. An **issuer** is the **URL that mints + signs
identity tokens** and publishes its signing keys at `<issuer>/.well-known/openid-configuration`.
Federation = *"trust tokens from issuer X with subject Y."*
- Two issuers here: **GitHub's** (`https://token.actions.githubusercontent.com`) trusted by the CI
  app reg; and **the AKS cluster's own** issuer (`oidc_issuer_url`, from `oidc_issuer_enabled`)
  trusted by the workload managed identities. A pod's projected SA token is **signed by the cluster
  issuer**; Azure validates it against that issuer's published keys.
- **A new cluster = a new issuer URL** → the pod federated-credentials must be recreated per cluster
  (why they live in `modules/aks`, not `foundation`).

## Gaps - identity concepts to also revise (not used here yet)
- **PIM** (Privileged Identity Management) - just-in-time elevation of the admin group.
- **Conditional Access** - MFA/device/location policies.
- **Custom RBAC roles** - vs the built-in ones we used.
- **Group-based vs direct assignments** - we use a group for cluster-admin; scale implications.
- **Secret rotation / Key Vault references** - and why federation sidesteps most rotation.
- **`azuread` group/app ownership + app roles / API permissions (Graph)**.

## Exercises

**Beginner.** Add a **Reader** role assignment for the GitHub SP scoped to the *foundation RG* (not the
subscription). Explain why narrowing scope matters. *Acceptance:* `terraform validate` passes; you can
state the scope difference.

**Intermediate.** Add a 5th workload identity `backup` (SA `backup` in ns `workloads`) that needs
**Storage Blob Data Contributor** on a storage account id passed as a new variable. Wire it through the
`for_each` map + a filtered role assignment. *Acceptance:* the plan shows
`azurerm_federated_identity_credential.wi["backup"]` + the new role assignment, and the subject is
`system:serviceaccount:workloads:backup`.

**Advanced (diagnose).** A pod using Workload Identity gets `AADSTS70021: No matching federated
identity record found`. The SA annotation is correct but the fed-cred `subject` says
`system:serviceaccount:default:app` while the pod runs in ns `workloads`. Explain the token-exchange
failure and fix the subject. Also: argue why you'd never "just add a client secret" instead.

<details>
<summary>Solutions</summary>

- **Beginner:** `resource "azurerm_role_assignment" "gh_reader" { scope = azurerm_resource_group.foundation.id; role_definition_name = "Reader"; principal_id = azuread_service_principal.github.object_id }`. Narrow scope = smaller blast radius if the CI identity is compromised.
- **Intermediate:** add `backup = { namespace = "workloads", service_account = "backup", key_vault = false, dns = false, storage = true }` to the map, add a `storage_account_id` var, and a role assignment `for_each = { for k,v in local.workload_identities : k => v if try(v.storage, false) }` with `role_definition_name = "Storage Blob Data Contributor"`, `scope = var.storage_account_id`.
- **Advanced:** the federated credential subject must **exactly** match `system:serviceaccount:<pod-namespace>:<sa-name>`; a mismatch means Azure finds no matching fed-cred → token exchange fails (`AADSTS70021`). Fix the `subject` namespace to `workloads`. Federation beats a client secret because there's no secret to store, leak, or rotate, and trust is pinned to a specific workload identity.
</details>

## See also
[AKS concepts](./aks.md) · [Terraform concepts](./terraform.md) · ADR-0003 (architecture) ·
`foundation/README.md` (the post-apply OIDC repo-variable wiring).
