# EPHEMERAL primary cluster — reads foundation outputs via remote state, renders via modules/aks.
# apply at session start, destroy at end. Cost stays €0 when down.

data "terraform_remote_state" "foundation" {
  backend = "azurerm"
  config = {
    resource_group_name  = var.foundation_state_resource_group
    storage_account_name = var.foundation_state_storage_account
    container_name       = var.foundation_state_container
    key                  = var.foundation_state_key
    use_azuread_auth     = true
  }
}

locals {
  f = data.terraform_remote_state.foundation.outputs
  tags = {
    project = "azure-cloud-platform"
    layer   = "ephemeral"
    managed = "terraform"
    cluster = "primary"
    ttl     = "${var.ttl_hours}h"
  }
}

module "aks" {
  source = "../../modules/aks"

  cluster_name        = var.cluster_name
  resource_group_name = var.resource_group_name
  location            = var.location
  kubernetes_version  = var.kubernetes_version
  tags                = local.tags

  nodes_subnet_id        = local.f.nodes_subnet_id
  acr_id                 = local.f.acr_id
  key_vault_id           = local.f.key_vault_id
  dns_zone_id            = local.f.dns_zone_id
  tenant_id              = local.f.tenant_id
  admin_group_object_ids = [local.f.admin_group_object_id]

  platform_vm_size     = var.platform_vm_size
  platform_node_count  = var.platform_node_count
  enable_workload_pool = var.enable_workload_pool
  workload_vm_size     = var.workload_vm_size
  workload_min_count   = var.workload_min_count
  workload_max_count   = var.workload_max_count
  enable_fallback_pool = var.enable_fallback_pool
  os_disk_size_gb      = var.os_disk_size_gb

  authorized_ip_ranges = var.authorized_ip_ranges # [] = public API (default); set in a --private session (ADR-0007)
}

output "cluster_name" {
  value = module.aks.cluster_name
}

output "resource_group" {
  value = module.aks.resource_group
}

output "get_credentials" {
  value = module.aks.get_credentials
}

output "workload_identity_client_ids" {
  value = module.aks.workload_identity_client_ids
}
