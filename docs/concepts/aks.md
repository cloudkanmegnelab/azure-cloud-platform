---
title: AKS Concepts (cluster/infra)
sidebar_position: 4
---

# AKS - revision, tied to this repo's real code

> This covers the **cluster/infra layer** that's real today in `modules/aks`. The **workload layer**
> (Deployments/Services/Ingress/HPA/PDB/NetworkPolicy manifests) is built in S5–S9 and gets its own
> track then - it's forward-referenced below, not faked. Identity bits link to
> [Azure identity](./azure-identity.md); HCL mechanics to [Terraform](./terraform.md).

## Map at a glance

| Concept | Where in `modules/aks/main.tf` |
|---|---|
| Managed control plane + Free/Standard tier (SLA) | `sku_tier = "Free"` |
| System vs user node pools | `default_node_pool` (platform) + `azurerm_kubernetes_cluster_node_pool` (spot, fallback) |
| VMSS node pools, labels | `type = "VirtualMachineScaleSets"`, `node_labels` |
| **Spot** pools (eviction, max price) | `priority = "Spot"`, `eviction_policy = "Delete"`, `spot_max_price = -1` |
| **Taints & tolerations** | the auto spot taint `kubernetes.azure.com/scalesetpriority=spot:NoSchedule` |
| **Cluster autoscaler** + priority expander | `auto_scaling_enabled`, `min_count`/`max_count` (spot 0→3, fallback 0→1) |
| **Azure CNI Overlay + Cilium** + network policy | `network_profile` (`network_plugin_mode = "overlay"`, `network_data_plane = "cilium"`) |
| OIDC issuer + Workload Identity | `oidc_issuer_enabled`, `workload_identity_enabled` → see [identity](./azure-identity.md) |
| AAD RBAC, local accounts off | `azure_active_directory_role_based_access_control`, `local_account_disabled` |
| OS disk size/type | `os_disk_size_gb`, `os_disk_type = "Managed"` |

---

## 1. Managed Kubernetes + tiers

**What.** AKS runs/upgrades the **control plane** for you; you own the **node pools** + workloads.
**Free** tier = no uptime SLA (fine < ~10 nodes / labs); **Standard** adds an API-server SLA (and
cost). *Standard SLA ≠ your app is HA - that's your replicas/PDB/zones.*

**Where.** `sku_tier = "Free"` (ADR-0003 - we flip to Standard only for a one-off SLA lab).

**Interview angle.** *"Free vs Standard AKS?"* → API-server SLA + uptime guarantee, not workload HA.
Know that the control plane is managed and mostly free; you pay for nodes.

### 1a. What the control plane actually is (components + role)

**What.** The control plane is the cluster's **brain** - the components that hold the desired state
and continuously reconcile the cluster toward it. Your containers run on **nodes** (the *data plane*);
the control plane only **decides** what runs where and fixes drift.

| Component | Job |
|---|---|
| **kube-apiserver** | the front door - the only thing that reads/writes cluster state; `kubectl`, the kubelets and every controller talk to it |
| **etcd** | the state store holding every object (desired + current) - the single source of truth |
| **kube-scheduler** | picks **which node** a new pod lands on (CPU/mem requests, taints/affinity - see §2/§3); it chooses, it doesn't launch |
| **kube-controller-manager** | the **reconcile loops** (`desired == actual`): Deployment/ReplicaSet/node controllers etc. - "observe → compare → act", which *is* Kubernetes |
| **cloud-controller-manager** | the Azure bridge - provisions Load Balancers for `Service type=LoadBalancer`, attaches disks for PVCs, registers/removes nodes |

```
 CONTROL PLANE (managed by Azure - decides)     NODES (your pools §2 - run pods)
 ├─ apiserver ← kubectl / all components         ├─ kubelet (runs pods, reports to apiserver)
 ├─ etcd (state)                          ⇄      ├─ kube-proxy / Cilium (pod networking §5)
 ├─ scheduler (placement)                        └─ containerd + YOUR pods
 └─ controllers (keep desired = actual)
```

**Where (AKS specifics).** In AKS these components run on **Azure-managed infrastructure you never SSH
into** - that's what "managed" means, and why `sku_tier` (§1) only describes *how well Azure runs that
control plane* (Free = no SLA). You manage only the **node pools** (§2). A brief control-plane outage
does **not** stop running pods serving traffic - it only blocks *changes* (deploy / scale / self-heal)
until it recovers.

**Interview angle.** *"Control plane vs nodes?"* → apiserver/etcd/scheduler/controllers **decide**;
kubelet/kube-proxy/runtime on the nodes **execute**. *"What breaks if the control plane is briefly
down?"* → not your traffic (pods keep running); you just can't reconcile or change the cluster.

## 2. Node pools - system vs user, and Spot

**What.** A **system** pool runs critical add-ons (CoreDNS, etc.); **user** pools run your workloads.
**Spot** pools use spare capacity at a big discount but can be **evicted** anytime.

**Where.** `default_node_pool` = the on-demand **platform** pool (stability floor). Two user pools:
**spot** (`priority = "Spot"`, autoscale 0→3) and **fallback** (on-demand, 0→1). `spot_max_price = -1`
means "pay up to the on-demand price" → never evicted *on price* (still evictable on *capacity*).

**Interview angle.** *"Spot in production?"* → only for interruptible/stateless workloads, with a
tolerant scheduler and an on-demand fallback; never for stateful/critical. Explain eviction vs the
`-1` max price.

## 3. Taints, tolerations, labels (scheduling)

**What.** A **taint** on a node repels pods unless they carry a matching **toleration**. **Labels** +
`nodeSelector`/affinity attract pods to nodes.

**Where.** AKS auto-applies `kubernetes.azure.com/scalesetpriority=spot:NoSchedule` to the spot pool;
our pools carry `node_labels = { pool = platform|workload|fallback }`. **Workloads must tolerate the
spot taint** to land there (that toleration is part of the workload manifests built in S7+).

**Interview angle.** *"How do you keep system pods off spot nodes / steer workloads onto them?"* →
taint the spot pool (AKS does) + add the toleration + a `nodeSelector`/affinity on the workload. Know
`NoSchedule` vs `PreferNoSchedule` vs `NoExecute`.

## 4. Autoscaling - three different things

**What.**
- **Cluster Autoscaler** = adds/removes **nodes** (what `auto_scaling_enabled` + min/max configure).
- **HPA** = scales **pod replicas** on CPU/mem/custom metrics (workload layer, S9).
- **KEDA/VPA** = event-driven / right-sizing (S9).

**Where.** `modules/aks` sets node autoscaling on the spot (0→3) and fallback (0→1) pools. The
**priority expander** (prefer Spot, so fallback is last resort) is set in the autoscaler profile /
Helm at the platform layer (S5–S6), noted in the module comment.

**Interview angle.** *"HPA vs Cluster Autoscaler?"* → pods vs nodes; they work together (HPA adds pods
→ pods go Pending → CA adds nodes). Don't conflate them (a very common interview trip-up).

## 5. Networking - Azure CNI Overlay + Cilium

**What.** **Azure CNI Overlay** gives pods IPs from a private **overlay** `pod_cidr` (not from the VNet
subnet → no subnet IP exhaustion). **Cilium** is the eBPF dataplane + **NetworkPolicy** engine.

**Where.** `network_profile { network_plugin = "azure", network_plugin_mode = "overlay",
network_data_plane = "cilium", network_policy = "cilium", service_cidr, dns_service_ip, pod_cidr }`.

**Interview angle.** *"CNI Overlay vs classic Azure CNI?"* → overlay = pods on a separate CIDR, nodes
on the subnet → scales to many pods without huge subnets. *"Why Cilium?"* → eBPF performance +
NetworkPolicy (default-deny comes in S8). Know `service_cidr` (ClusterIP range) vs `pod_cidr`.

## 6. OS disks + identity (links)

- **OS disk:** `os_disk_size_gb = 32`, `os_disk_type = "Managed"` - ADR-0004 cost lever; **Ephemeral**
  OS disk isn't available on D2as_v5 (no temp disk). SKU (Standard/Premium) isn't exposed by the AKS
  resource → size is the lever.
- **Identity:** OIDC issuer + Workload Identity + AAD RBAC + AcrPull → all in
  [Azure identity](./azure-identity.md). `az aks get-credentials` does an **Entra** login (device code).

---

## Forward-referenced (built later - not in the repo yet, so NOT faked)
These land as real manifests in `platform/` + `workloads/` per the [roadmap](../learning-roadmap.md),
and get their own concept track then:
- **Workloads (S7+):** Deployment/ReplicaSet/StatefulSet/DaemonSet, Service, probes, rolling updates.
- **Ingress (S5):** Traefik via **Gateway API**.
- **Scaling (S9):** HPA, **KEDA**, Argo Rollouts canary/blue-green.
- **Reliability (S8/S10):** **PodDisruptionBudget**, ResourceQuota/LimitRange, PodSecurity, probes.
- **Security (S8):** **Cilium NetworkPolicy** (default-deny), Kyverno policies.

## Exercises (safe - `validate`/`plan` only, no apply)

**Beginner.** Add a `node_labels = { workload = "ai" }` and a matching taint to the `ai` profile's
spot pool, and explain which pods would then schedule there. *Acceptance:* `validate` passes; you can
describe the toleration a workload needs.

**Intermediate.** In a new profile `memory.tfvars`, set the spot pool to `Standard_E2as_v5`, max 2,
and explain the cost vs the default `D2as_v5` (tie to ADR-0004). *Acceptance:* `plan` with the profile
shows the new VM size + max.

**Advanced (diagnose).** After a future deploy, a pod is stuck `Pending`:
`0/3 nodes are available: 3 node(s) had untolerated taint {kubernetes.azure.com/scalesetpriority: spot}`.
Explain the cause and write the toleration the Deployment needs. Then explain why the **fallback**
pool wouldn't help unless the pod *also* tolerates (it doesn't) - i.e. what actually happens when Spot
capacity is 0.

<details>
<summary>Solutions</summary>

- **Beginner:** the pool is tainted, so only pods with a toleration for `workload=ai` (and/or a
  `nodeSelector`/affinity on the label) schedule there; untolerating pods avoid it.
- **Intermediate:** `workload_vm_size = "Standard_E2as_v5"`, `workload_max_count = 2`. E-series is
  memory-optimized → higher €/node than D-series; justified only for memory-bound AI workloads, and
  capped at 2 to protect the budget.
- **Advanced:** the Deployment needs
  `tolerations: [{ key: "kubernetes.azure.com/scalesetpriority", operator: "Equal", value: "spot", effect: "NoSchedule" }]`.
  The fallback pool is **on-demand (untainted)**, so a pod that tolerates spot *can* also land on
  fallback; when Spot capacity = 0 the cluster autoscaler (priority expander prefers Spot, falls back)
  scales the fallback pool 0→1 to place it. A pod with **no** toleration can only ever use the
  platform/fallback (untainted) pools.
</details>

## See also
[Azure identity](./azure-identity.md) · [Terraform](./terraform.md) · ADR-0003 (the two-pool design) ·
ADR-0004 (disk/VM cost) · `modules/aks/README.md`.
