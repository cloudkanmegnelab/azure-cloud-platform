# Ephemeral AKS cluster — ADR-0003 two-pool design + per-cluster Workload Identity.
# The RG is tagged layer=ephemeral: down.sh refuses to destroy anything else.

resource "azurerm_resource_group" "cluster" {
  name     = var.resource_group_name
  location = var.location
  tags     = var.tags
}

resource "azurerm_kubernetes_cluster" "this" {
  name                = var.cluster_name
  location            = azurerm_resource_group.cluster.location
  resource_group_name = azurerm_resource_group.cluster.name
  dns_prefix          = var.cluster_name
  kubernetes_version  = var.kubernetes_version
  sku_tier            = "Free"

  oidc_issuer_enabled       = true
  workload_identity_enabled = true
  local_account_disabled    = true

  # Platform pool: on-demand, non-Spot — the stability floor for the platform stack.
  default_node_pool {
    name                        = "platform"
    vm_size                     = var.platform_vm_size
    node_count                  = var.platform_node_count
    auto_scaling_enabled        = false
    os_disk_size_gb             = var.os_disk_size_gb
    os_disk_type                = "Managed"
    os_sku                      = "Ubuntu"
    vnet_subnet_id              = var.nodes_subnet_id
    type                        = "VirtualMachineScaleSets"
    temporary_name_for_rotation = "platftmp"
    node_labels                 = { "pool" = "platform" }
  }

  identity {
    type = "SystemAssigned"
  }

  # Azure CNI Overlay + Cilium dataplane + Cilium network policy.
  network_profile {
    network_plugin      = "azure"
    network_plugin_mode = "overlay"
    network_policy      = "cilium"
    network_data_plane  = "cilium"
    load_balancer_sku   = "standard"
    service_cidr        = "172.16.0.0/16"
    dns_service_ip      = "172.16.0.10"
    pod_cidr            = "10.244.0.0/16"
  }

  # API-server access (ADR-0007). Empty list = PUBLIC API (default lab; €0-idle, authenticated by Entra
  # — not anonymous). In a `--private` hardening session, set `authorized_ip_ranges` to the owner + the
  # self-hosted-runner IPs → restricts the API, clearing Trivy AZU-0041. Flag-gated so the default plan is
  # unchanged (no block emitted when the list is empty).
  dynamic "api_server_access_profile" {
    for_each = length(var.authorized_ip_ranges) > 0 ? [1] : []
    content {
      authorized_ip_ranges = var.authorized_ip_ranges
    }
  }

  # Entra-integrated RBAC; local admin accounts off (identity is the perimeter).
  azure_active_directory_role_based_access_control {
    azure_rbac_enabled     = true
    tenant_id              = var.tenant_id
    admin_group_object_ids = var.admin_group_object_ids
  }

  tags = var.tags
}

# Workload pool — Spot, autoscale 0->N. AKS auto-applies the spot taint; we declare it to match.
resource "azurerm_kubernetes_cluster_node_pool" "workload" {
  count                 = var.enable_workload_pool ? 1 : 0
  name                  = "spot"
  kubernetes_cluster_id = azurerm_kubernetes_cluster.this.id
  vm_size               = var.workload_vm_size
  mode                  = "User"
  os_disk_size_gb       = var.os_disk_size_gb
  os_disk_type          = "Managed"
  vnet_subnet_id        = var.nodes_subnet_id
  auto_scaling_enabled  = true
  min_count             = var.workload_min_count
  max_count             = var.workload_max_count
  priority              = "Spot"
  eviction_policy       = "Delete"
  spot_max_price        = -1

  node_labels = {
    "pool"                                  = "workload"
    "kubernetes.azure.com/scalesetpriority" = "spot"
  }
  node_taints = ["kubernetes.azure.com/scalesetpriority=spot:NoSchedule"]

  tags = var.tags
}

# Fallback pool — on-demand 0-1. Cluster-autoscaler priority expander prefers Spot, so this
# only scales up when Spot capacity is unavailable (configured in the autoscaler profile / Helm).
resource "azurerm_kubernetes_cluster_node_pool" "fallback" {
  count                 = var.enable_fallback_pool ? 1 : 0
  name                  = "fallback"
  kubernetes_cluster_id = azurerm_kubernetes_cluster.this.id
  vm_size               = var.fallback_vm_size
  mode                  = "User"
  os_disk_size_gb       = var.os_disk_size_gb
  os_disk_type          = "Managed"
  vnet_subnet_id        = var.nodes_subnet_id
  auto_scaling_enabled  = true
  min_count             = 0
  max_count             = 1
  node_labels           = { "pool" = "fallback" }
  tags                  = var.tags
}

# Kubelet identity -> AcrPull on the shared ACR (no imagePullSecret needed).
resource "azurerm_role_assignment" "acr_pull" {
  scope                = var.acr_id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_kubernetes_cluster.this.kubelet_identity[0].object_id
}

# ---------------------------------------------------------------------------
# Per-cluster Workload Identities — recreated on EVERY apply (new OIDC issuer).
# Each UAMI is federated to a specific k8s ServiceAccount and granted exactly
# the Azure role it needs. Annotate the SA with its client_id (see outputs).
# ---------------------------------------------------------------------------
locals {
  workload_identities = {
    eso          = { namespace = "external-secrets", service_account = "external-secrets", key_vault = true, dns = false }
    app          = { namespace = "workloads", service_account = "app", key_vault = true, dns = false }
    cert_manager = { namespace = "cert-manager", service_account = "cert-manager", key_vault = false, dns = true }
    external_dns = { namespace = "external-dns", service_account = "external-dns", key_vault = false, dns = true }
  }
}

resource "azurerm_user_assigned_identity" "wi" {
  for_each            = local.workload_identities
  name                = "uami-${var.cluster_name}-${each.key}"
  resource_group_name = azurerm_resource_group.cluster.name
  location            = azurerm_resource_group.cluster.location
  tags                = var.tags
}

resource "azurerm_federated_identity_credential" "wi" {
  for_each            = local.workload_identities
  name                = "fic-${each.key}"
  resource_group_name = azurerm_resource_group.cluster.name
  parent_id           = azurerm_user_assigned_identity.wi[each.key].id
  audience            = ["api://AzureADTokenExchange"]
  issuer              = azurerm_kubernetes_cluster.this.oidc_issuer_url
  subject             = "system:serviceaccount:${each.value.namespace}:${each.value.service_account}"
}

resource "azurerm_role_assignment" "wi_key_vault" {
  for_each             = { for k, v in local.workload_identities : k => v if v.key_vault }
  scope                = var.key_vault_id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.wi[each.key].principal_id
}

resource "azurerm_role_assignment" "wi_dns" {
  for_each             = { for k, v in local.workload_identities : k => v if v.dns }
  scope                = var.dns_zone_id
  role_definition_name = "DNS Zone Contributor"
  principal_id         = azurerm_user_assigned_identity.wi[each.key].principal_id
}
