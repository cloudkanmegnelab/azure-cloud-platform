---
sidebar_position: 10
---

# Operator Notes - azure-cloud-platform (ephemeral AKS lab)

> **Ta référence perso pour opérer / débugger / étendre + monter la pipeline** - avec ou sans agent.
> Design : `docs/adr/0001-cadrage-decisions.md` + `README.md`. Ici = le "comment je fais / débugge".
> Dernière maj : 2026-12-11.

## 1. C'est quoi (30 s)
Un **cluster AKS éphémère** : `terraform apply` en début de session, `terraform destroy` à la fin →
retour à ~0 €. Principe : **détruire, pas arrêter** (une VM arrêtée facture quand même disques + IP).
C'est le substrat **k8s / cloud-native / CV** (complément de la prod always-on `shared-infra`).

## 2. Ce qui est scaffoldé (et ce qui manque)
| Fait ✓ | Fichier |
|---|---|
| Décisions cadrage (5) | `docs/adr/0001-cadrage-decisions.md` |
| Cluster AKS éphémère | `terraform/clusters/primary/{versions,variables,main}.tf` |
| Profil `plateforme` | `terraform/clusters/primary/profiles/plateforme.tfvars` |
| Lifecycle (cluster-aware) | `scripts/{up,down,check-orphans}.sh` - `up.sh <cluster> <profile>` |
| Plan directeur + ADRs | `docs/00-master-plan.md`, `docs/adr/0002..0004` |

> Note - **Migration en cours (étape 3) :** le `main.tf` actuel de `clusters/primary` = l'ancien design
> (1× B2s système + pool Spot). Il sera remplacé via `terraform/modules/aks` par le design
> ADR-0003 (**pool plateforme on-demand 2× D2as_v5 + pool workload Spot 0→3**). Les deux seront
> changés ensemble - pour l'instant les chemins ci-dessous sont à jour, pas encore le design des pools.

| À faire | Pourquoi |
|---|---|
| `terraform/foundation/` (state storage, Key Vault, budget - **permanent**, état séparé) | pour que `destroy` du cluster ne touche JAMAIS le permanent |
| backend `azurerm` (state distant) sur le foundation | aujourd'hui état **local** (scaffold) |
| `.github/workflows/` (terraform-plan · lab-up/down · nightly-destroy 21h · weekly-cost-report) | la pipeline (§6) |
| `platform/` (Argo CD app-of-apps) + `workloads/` (enterprise/startup/ai) | GitOps + apps |
| Entra group `lab-admins` + OIDC federation pour Actions | auth (§5, §6) |

## 3. Ce que crée le Terraform cluster (`main.tf`)
- `azurerm_resource_group.primary` (**rg-aks-lab-primary**, tagué `layer=ephemeral` → le filet de `down.sh`)
- `azurerm_kubernetes_cluster.primary` : **Free tier**, **CNI Overlay + Cilium**, **Workload Identity** + OIDC issuer, **Entra RBAC + local_account_disabled**, pool système **B2s** (1 nœud, disque 30 Go)
- `azurerm_kubernetes_cluster_node_pool.apps` (si `enable_apps_pool`) : **Spot** `D2as_v5`, **autoscale 0-3**

## 4. Prérequis AVANT de pouvoir `apply`
1. `az login` (fait).
2. `terraform/clusters/primary/terraform.tfvars` avec `subscription_id = "fd0b9d4a-…"` (gitignored).
3. (reco) un **groupe Entra `lab-admins`** → mettre son object id dans le profil `admin_group_object_ids`
   (sinon, comme `local_account_disabled=true`, personne n'a admin → tu devras t'ajouter via Azure RBAC).
4. (plus tard) le **foundation** + backend state distant - pour l'instant l'état est local, OK pour tester.

## 5. Lancer / arrêter une session
```bash
./scripts/up.sh primary plateforme     # terraform apply (crée le cluster) - ~5-10 min
az aks get-credentials -g rg-aks-lab-primary -n aks-lab-primary --overwrite-existing   # kubeconfig (Entra)
kubectl get nodes
# ... session : GitOps, labs, incident drill, démo ...
./scripts/down.sh primary               # dump données → terraform destroy (refuse si RG pas tagué layer=ephemeral) → ~0 €
./scripts/check-orphans.sh              # disques / IP publiques / MC_* / snapshots laissés
```

## 6. Monter la pipeline CI/CD (le prochain gros morceau)
Objectif : **GitHub Actions + OIDC (zéro secret Azure dans Git)**. Les pièces (à créer dans `.github/workflows/`) :
1. **Federation OIDC** (une fois, dans `bootstrap/`) : une **App Registration Entra** + **federated credential**
   liée au repo GitHub (`repo:cloudkanmegnelab/azure-cloud-platform:ref:refs/heads/main` + sur les PR) →
   le workflow s'authentifie **sans secret** via `azure/login@v2` (`client-id`/`tenant-id`/`subscription-id` en *vars*, pas secrets).
2. **`terraform-plan.yml`** (sur PR) : `terraform init/validate/plan` → commente le plan sur la PR.
3. **`lab-up.yml`** / **`lab-down.yml`** (workflow_dispatch) : `./scripts/up.sh <profile>` / `down.sh` - démarrer/détruire à la demande.
4. **`nightly-destroy.yml`** (cron `0 21 * * *`) : `down.sh` + `check-orphans.sh` → filet anti-oubli (le cœur du ≤30 €).
5. **`weekly-cost-report.yml`** (cron hebდ) : `az consumption`/Cost Management API → résumé coût.
> Quand tu voudras, je scaffolde ces 5 workflows + le `bootstrap/` OIDC. (À faire ensemble pour l'App Registration.)

## 7. Débugger (symptôme → check)
| Symptôme | Check / fix |
|---|---|
| `terraform validate` erreur de champ | azurerm 4.x renomme des args (ex. `network_data_plane`, pas `network_dataplane`). Relancer `terraform validate`. |
| apply "Out of host capacity" / quota | le shape B2s/D2as peut manquer → changer de région (`location`) ou de VM size ; vérifier le quota `az vm list-usage -l francecentral` |
| `kubectl` → Forbidden | `local_account_disabled=true` → il faut un **rôle Azure RBAC** (Azure Kubernetes Service RBAC Cluster Admin) sur ton user/groupe |
| pods Spot évincés | normal (Spot) ; `spot_max_price=-1` évite l'éviction prix, mais capacité possible → tolérer/retry |
| coût qui monte | `./scripts/check-orphans.sh` (disques/IP/MC_* orphelins) + alertes budget 15/24/30 € |

## 8. Garde-fous coût (rappel)
Free tier · B2s système · **Spot** app (budget calculé au prix *non*-Spot) · disque 30 Go · **1 seul Gateway**
(pas de LoadBalancer par app) · obs **in-cluster** (pas Log Analytics facturé). Le **vrai garde-fou = `down.sh`
+ `nightly-destroy`** ; les alertes budget ne font qu'avertir.

## 9. Statut
- ✓ Scaffold : cluster Terraform (validé après le fix `network_data_plane` - **re-valider** : `cd terraform/clusters/primary && terraform validate`) + scripts lifecycle (cluster-aware) + décisions + docs/ADRs.
- Prochains : `foundation/` + state distant · workflows CI (§6) · Argo CD + workloads · groupe Entra `lab-admins`.
- Note - **Rien n'est appliqué** - aucun `terraform apply` lancé (coût actuel = 0 €).

## 10. Pièges (gotchas)
- **Portail Azure = exploration seulement.** On crée tout via Terraform (`terraform/clusters/primary`), jamais à la main
  (sinon pas de `destroy` propre, et ça casse le ≤30 €). Au "Create", choisir **"Cluster Kubernetes"** (standard), **pas "automatique"** (AKS Automatic force le tier Standard payant).
- **azurerm 4.x** : noms d'args qui changent (`network_data_plane`, `auto_scaling_enabled`, `admin_group_object_ids`).
- **local_account_disabled** → prévoir le groupe Entra admin AVANT, sinon accès kubectl bloqué.
- **Spot** : parfait pour le coût, mais tolérer les évictions (ne pas y mettre d'état critique).
