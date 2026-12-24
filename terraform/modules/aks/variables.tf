variable "cluster_name" { type = string }
variable "resource_group_name" { type = string }
variable "location" { type = string }
variable "kubernetes_version" {
  type    = string
  default = null
}
variable "tags" {
  type    = map(string)
  default = {}
}

# --- from foundation (remote state) ---
variable "nodes_subnet_id" { type = string }
variable "acr_id" { type = string }
variable "key_vault_id" { type = string }
variable "dns_zone_id" { type = string }
variable "tenant_id" { type = string }
variable "admin_group_object_ids" {
  type    = list(string)
  default = []
}

# AKS API-server authorized IP ranges (CIDRs). Empty = public API (default lab, Entra-authenticated).
# Set in a `--private` session (owner + runner IPs) to clear Trivy AZU-0041. See docs/adr/0007.
variable "authorized_ip_ranges" {
  type    = list(string)
  default = []
}

# --- platform pool (on-demand; hosts Argo/Traefik/ESO/cert-manager/Kyverno/Prometheus/Grafana) ---
variable "platform_vm_size" {
  type    = string
  default = "Standard_D2as_v5"
}
variable "platform_node_count" {
  type    = number
  default = 2
}

# --- workload pool (Spot; enterprise/startup workloads tolerate the AKS spot taint) ---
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

# --- fallback pool (on-demand 0-1; absorbs workloads when Spot capacity = 0) ---
variable "enable_fallback_pool" {
  type    = bool
  default = true
}
variable "fallback_vm_size" {
  type    = string
  default = "Standard_D2as_v5"
}

variable "os_disk_size_gb" {
  type        = number
  default     = 32
  description = "30-64 keeps disk cost down (ADR-0004). D2as_v5 has no temp disk => Managed, not Ephemeral."
}
