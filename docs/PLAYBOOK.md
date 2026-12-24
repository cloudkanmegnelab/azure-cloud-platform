---
sidebar_position: 2
---

# Playbook — Azure Cloud Platform (ephemeral AKS lab)

> **The one page you open to operate the lab.** Index + the daily loop + checklists. Deep detail is
> in the runbooks it links. Design/why lives in [00-master-plan](./00-master-plan.md) + the
> ADRs: [0001 cadrage](./adr/0001-cadrage-decisions.md) · [0002 substrates](./adr/0002-three-substrates.md) · [0003 architecture](./adr/0003-hybrid-aks-architecture.md) · [0004 cost](./adr/0004-cost-and-budget-model.md). Personal FR quick-ref: [operator-notes](./operator-notes.md).

## How to use this
- **Rebuild the whole thing from zero (for a company/startup)** → the [reproduction playbook](./runbooks/build-from-zero.md) — end-to-end, company-agnostic, with the real gotchas.
- **First time ever (this lab)** → do the [one-time setup](./runbooks/one-time-setup.md) once (bootstrap + foundation + GitHub OIDC + DNS delegation).
- **Every lab day** → follow [the daily session](./runbooks/session-lifecycle.md) (morning up → work → evening down).
- **Something broke** → [troubleshooting](./runbooks/troubleshooting.md) (symptom → fix).
- **Reusing this for a new project / interview** → [reuse playbook](./reuse-playbook.md).

## The daily loop (at a glance)

```
08:00  ./scripts/up.sh primary <profile>     # apply ephemeral cluster (~5-10 min)
       az aks get-credentials ...            # Entra-gated kubeconfig
       # Argo CD app-of-apps syncs platform/ then workloads/ (DNS + TLS restored)   ~10-20 min
10:00  … engineering: the session's roadmap goal (S1..S12) …
16:30  validate: kubectl get / dashboards / the session's "Done=" artifact committed
17:00  ./scripts/down.sh primary             # dump data → destroy → €0
       ./scripts/check-orphans.sh            # nothing left behind
21:00  nightly-destroy (CI safety net) runs regardless
```

**Profile per session kind:** `briques` (infra/platform days S1-S6) · `plateforme` (workload days S7-S11) · `ai` (S12). See [learning-roadmap](./learning-roadmap.md).

## Pre-session checklist
- [ ] `az account show` is the right subscription; `az login` fresh if needed.
- [ ] `terraform.tfvars` present in the cluster dir (subscription id + bootstrap SA name).
- [ ] You're in the `lab-admins` Entra group (else kubectl is Forbidden — local accounts are off).
- [ ] Budget is green (`./scripts/cost-report.sh`) — month-to-date under 30 €.
- [ ] You know the session's **Done=** goal (one roadmap row).

## Post-session checklist (the money-saver)
- [ ] `down.sh` returned "cluster DÉTRUIT" (data dumped first).
- [ ] `check-orphans.sh` clean — **no** stray disks / public IPs / `MC_*` RGs / Standard LB.
- [ ] Only the **permanent** RGs remain (`rg-platform-state`, `rg-platform-foundation`, `rg-ai-tokens`).
- [ ] The session artifact (runbook/ADR/dashboard/demo) is committed.
- [ ] `cost-report.sh` logged the session (so the roadmap slips visibly, not silently).

## Golden rules
1. **Destroy, don't stop.** A stopped cluster still bills disks + IPs. The guard is `down.sh` + `nightly-destroy` + `check-orphans`, never just the budget alert.
2. **Portal = read-only.** Everything is created by Terraform; nothing by hand (or `destroy` leaks).
3. **No secrets in Git.** OIDC for CI, Workload Identity for pods, Key Vault for the rest.
4. **Foundation is sacred.** The session lifecycle never touches `rg-platform-*`; `down.sh` refuses any RG not tagged `layer=ephemeral`.
5. **Pace GitHub/git to human speed.** No bursts of push/PR/merge (anti-suspension).
