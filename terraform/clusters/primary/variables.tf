variable "subscription_id" {
  type        = string
  description = "Azure subscription GUID (terraform.tfvars, gitignored)."
}

variable "location" {
  type    = string
  default = "francecentral"
}

variable "cluster_name" {
  type    = string
  default = "aks-lab-primary"
}

variable "resource_group_name" {
  type        = string
  default     = "rg-aks-lab-primary"
  description = "EPHEMERAL RG (tagged layer=ephemeral by the module) — down.sh only destroys this tag."
}

variable "kubernetes_version" {
  type    = string
  default = null
}

variable "ttl_hours" {
  type    = number
  default = 8
}

# AKS API authorized IP CIDRs. Empty = public API (default lab). In a `--private` session, up.sh computes
# the owner IP (curl ifconfig.me) and passes TF_VAR_authorized_ip_ranges=["x.x.x.x/32"] → clears AZU-0041.
variable "authorized_ip_ranges" {
  type    = list(string)
  default = []
}

# --- sizing (set per profile tfvars) ---
variable "platform_vm_size" {
  type    = string
  default = "Standard_D2as_v5"
}
variable "platform_node_count" {
  type    = number
  default = 2
}
variable "enable_workload_pool" {
  type    = bool
  default = true
}
variable "workload_vm_size" {
  type    = string
  default = "Standard_D2as_v5"
}
variable "workload_min_count" {
  type    = number
  default = 0
}
variable "workload_max_count" {
  type    = number
  default = 3
}
variable "enable_fallback_pool" {
  type    = bool
  default = true
}
variable "os_disk_size_gb" {
  type    = number
  default = 32
}

# --- foundation remote state (azurerm backend; SA from bootstrap) ---
variable "foundation_state_resource_group" {
  type    = string
  default = "rg-platform-state"
}
variable "foundation_state_storage_account" {
  type        = string
  description = "The bootstrap storage account name (terraform.tfvars)."
}
variable "foundation_state_container" {
  type    = string
  default = "tfstate"
}
variable "foundation_state_key" {
  type    = string
  default = "foundation.tfstate"
}
