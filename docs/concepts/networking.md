---
title: Networking
sidebar_position: 6
---

# Azure + AKS networking - revision, tied to this repo's real code

> The building blocks you'll be asked about (VNet / subnet / NSG) + how AKS layers pod networking on
> top, all mapped to your `foundation` and `modules/aks`.

## Map at a glance

| Concept | Where in this repo |
|---|---|
| **VNet** (private network) | `foundation/main.tf` - `vnet-lab` (`10.10.0.0/16`) |
| **Subnet** (segment of a VNet) | `foundation/main.tf` - `snet-aks-nodes` (`10.10.0.0/20`) |
| **NSG** (L3/L4 firewall) | `foundation/main.tf` - `nsg-aks-nodes` + subnet association |
| **CNI Overlay + Cilium** | `modules/aks/main.tf` - `network_profile` |
| **service_cidr / dns_service_ip** | `modules/aks` - `172.16.0.0/16` / `172.16.0.10` |
| **pod_cidr** (overlay) | `modules/aks` - `10.244.0.0/16` |
| **Standard Load Balancer** | `modules/aks` - `load_balancer_sku = "standard"` |

---

## 1. VNet - your private network
A **Virtual Network** is an isolated private network in Azure, defined by an **address space** (CIDR).
Everything inside can talk privately; nothing comes in from outside unless you allow it.
`foundation`: `vnet-lab` = `10.10.0.0/16` (65k addresses).

## 2. Subnet - a slice of the VNet
A **subnet** carves the VNet into segments, each its own CIDR *inside* the VNet's range. Resources
(like AKS nodes) attach to a subnet and get an IP from it. `foundation`: `snet-aks-nodes` =
`10.10.0.0/20` (~4k addresses) - the nodes live here.

## 3. NSG - the subnet's stateful L3/L4 firewall
A **Network Security Group** is a prioritized list of **allow/deny** rules matching traffic by
**source + destination + port + protocol + direction**, with a **priority** (lower = first). It's
**stateful** (allow inbound → return traffic auto-allowed) and attaches to a **subnet** or a **NIC**.
Default rules allow intra-VNet + outbound internet and **deny inbound from internet**; your rules
override by priority. `foundation`: `nsg-aks-nodes` is attached to the nodes subnet (no custom rules
yet - the hook for hardening at S8).

## 4. AKS pod networking - CNI Overlay + Cilium
Nodes get subnet IPs; **pods get IPs from a separate overlay range** (`pod_cidr`), **not** the
subnet. That's **Azure CNI Overlay** - it avoids **subnet IP exhaustion** (classic Azure CNI gives
every pod a subnet IP → huge subnets needed). **Cilium** is the eBPF dataplane + the in-cluster
**NetworkPolicy** engine. `modules/aks`:
```hcl
network_profile {
  network_plugin      = "azure"
  network_plugin_mode = "overlay"     # pods on pod_cidr, not the subnet
  network_policy      = "cilium"
  network_data_plane  = "cilium"
  service_cidr = "172.16.0.0/16"      # ClusterIP (k8s Services) range - internal, virtual
  dns_service_ip = "172.16.0.10"      # CoreDNS, inside service_cidr
  pod_cidr     = "10.244.0.0/16"      # overlay pod IPs
  load_balancer_sku = "standard"
}
```
**Three non-overlapping ranges:** VNet/subnet (nodes) · `pod_cidr` (pods, overlay) · `service_cidr`
(virtual ClusterIPs). They must **not** overlap each other or anything you peer with.

## 5. The defense-in-depth layering (don't conflate these)

| Layer | Scope | Controls | In this project |
|---|---|---|---|
| **NSG** | subnet / NIC (L3/L4) | IPs, ports, protocols | `foundation` nodes NSG |
| **Cilium NetworkPolicy** | pod-to-pod, in-cluster | which pods talk to which | AKS (rules at S8) |
| **Identity (Entra/RBAC)** | who (users/workloads) | authN/authZ | foundation + Workload Identity |
| **WAF / Azure Firewall** | L7 / managed egress | HTTP rules / egress | prod-hardening (later) |

They **stack** - an NSG (L3/L4) is not a NetworkPolicy (pod-level) is not a WAF (L7).

## Interview one-liners
- **NSG:** "stateful L3/L4 allow/deny firewall on a subnet/NIC, rules by 5-tuple + priority."
- **CNI Overlay:** "pods get overlay IPs (`pod_cidr`), nodes get subnet IPs → scales pods without
  exhausting the subnet; Cilium gives eBPF + NetworkPolicy."
- **service_cidr vs pod_cidr:** "ClusterIP (virtual service) range vs real pod IP range - must not
  overlap."

## Deep dive - Cilium / eBPF

- **eBPF** = a Linux kernel technology that runs small, sandboxed programs **inside the kernel** on
  events (network packets, syscalls) - no kernel modules, no per-packet userspace proxy. Fast +
  programmable.
- **Cilium** = a CNI built on eBPF: it does pod networking, **NetworkPolicy** enforcement (L3/L4, and
  L7 with Cilium policies), service load-balancing, and observability (**Hubble**) - **in-kernel via
  eBPF instead of iptables**.
- *Here:* AKS is `network_data_plane = "cilium"` + `network_policy = "cilium"` (with CNI Overlay) →
  the dataplane and pod-to-pod policy run on eBPF.
- **vs kube-proxy/iptables:** eBPF scales better (no long linear iptables chains) and enables richer
  policy + visibility. **vs an NSG:** Cilium is **inside** the cluster at **pod** level; the NSG is at
  the **subnet** (L3/L4) - see the layering table above.
- **Interview:** *"Cilium is an eBPF-based CNI - pod networking, NetworkPolicy and LB done in-kernel
  via eBPF rather than iptables; faster and observable via Hubble."*

## Gaps - networking to also revise (not in this lab yet)
- **Private cluster** (no public API server) + **Private Endpoints / Private Link**.
- **Hub-and-spoke** topology + VNet **peering** (vs our single VNet).
- **Azure Firewall / UDR** (forced egress), **DNS Private Resolver**.
- **Service tags** + **Application Security Groups (ASGs)** in NSG rules.
- Ingress: **Gateway API (Traefik)** at S5 - the L7 entry the LB fronts.

## Exercises

**Beginner.** From `foundation` + `modules/aks`, write down the four CIDRs (VNet, nodes subnet,
pod_cidr, service_cidr) and say which thing lives in each. *Acceptance:* none overlap; you can say
"nodes↔subnet, pods↔pod_cidr, Services↔service_cidr".

**Intermediate.** Add an NSG rule to `nodes` that **denies inbound TCP 22 from the internet**
(priority e.g. 400). Explain why you don't need a matching outbound rule (stateful) and how priority
interacts with the default rules. *Acceptance:* `terraform validate` passes; rule is inbound/Deny/22.

**Advanced.** Explain, in one paragraph each: (a) why CNI **Overlay** avoids subnet IP exhaustion
that classic Azure CNI hits; (b) what breaks if `service_cidr` overlaps the VNet or a peered network.

<details>
<summary>Solution notes</summary>

- CIDRs: VNet `10.10.0.0/16`, subnet `10.10.0.0/20` (nodes), pod_cidr `10.244.0.0/16` (pods),
  service_cidr `172.16.0.0/16` (ClusterIPs). All disjoint.
- NSG rule: `azurerm_network_security_rule` direction=Inbound, access=Deny, protocol=Tcp,
  destination_port_range=22, source_address_prefix="Internet", priority=400. Stateful → no outbound
  needed. Priority 400 beats the default "allow intra-VNet"/"deny internet" ordering as written.
- (a) Overlay pods draw from a private `pod_cidr` that isn't routed in the VNet, so pod count isn't
  bounded by subnet size; classic CNI assigns each pod a subnet IP → you'd need enormous subnets.
  (b) Overlapping `service_cidr` makes routing ambiguous - Azure can't tell a virtual ClusterIP from
  a real VNet/peered address → broken/blackholed traffic. Keep the three ranges disjoint.
</details>

## See also
[AKS](./aks.md) · [Landing zone](./landing-zone.md) · [Terraform](./terraform.md) ·
`foundation/main.tf` · `modules/aks/main.tf`.
