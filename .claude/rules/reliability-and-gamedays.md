# Reliability as Evidence — SLOs, Game Days, incidents, postmortems (Azure lab edition)

**The constraint (always-on):** "how do you *know* it's reliable?" is answered with **SLO → SLIs → error
budget → alerts → incident response → postmortem → chaos testing**, not *"I run Kubernetes."* On an
**ephemeral** AKS lab you **induce** failures within a session, measure recovery, and write it up — that
operational trace is the strongest **SRE** evidence (`docs/role-competency-matrix.md`).

## SLO register — per prod-grade service, scaled by profile (`workload-profiles.md`)
A prod-grade service is not "done" without an **SLO contract** (not just dashboards) in
`docs/reliability/slo-register.md`: **SLIs** (availability / p95-latency / event-lag) · **SLOs**
(*modest + honest*, lab-sized) · **error budget** (`1 − SLO`; burn → freeze risky changes) · **RTO/RPO**
for stateful (proven by a DR drill). Checked at the **QA gate** + the Definition of Done.
- 🏢 **Enterprise (ktayl):** full SLO register **+ a DR drill** (RTO/RPO proven) — regulated, DORA-shaped.
- 🚀 **Startup (retrieva):** **modest SLOs + canary rollback** (Argo Rollouts); add a DR drill when the data
  matters. Don't gold-plate an MVP's reliability — but do set *a* target and measure against it.

## The ephemeral-lab reality (what "reliability" means when the cluster is destroyed nightly)
The lab's defining trait reshapes two things:
- **Availability SLO is *in-session*** — the cluster is *intended* to be absent out of hours (`down.sh`);
  "99.9% uptime" is meaningless. Measure availability/latency **while a session runs**, against synthetic load.
- **RPO/RTO are about the daily-rebuild seam, not node failure** — the real recovery drill is:
  *data dumped to Blob before `down.sh` → `up.sh` rebuilds → data restored → service healthy*. **That seam
  IS the DR story** (`cloud-ops.md`); time it and record RPO (how much the dump could lose) + RTO
  (rebuild-to-healthy, which also counts against the 8h budget).

## Failure-scenario catalog (the standing Game Day set — Azure-mapped)
Induce on the dev namespace first; record each in a postmortem. Scenarios:
01 **baseline** · 02 **traffic ×10** (HPA/KEDA scale-out holds?) · 03 **DB down** (CNPG failover / managed
Postgres reconnect) · 04 **dependency/LLM down** (the gateway or a downstream — best-effort vs fail) ·
05 **bad deploy** (does the Argo Rollouts canary + health gate auto-abort?) · 06 **security** (a bad token /
missing netpol) · 07 **spot eviction / node loss** (Azure reclaims a Spot node — do workloads reschedule to
the on-demand pool?) · 08 **DR = the daily-rebuild seam** (dump → destroy → rebuild → restore → verify).

> Scenario 07 is the Azure-native replacement for the old "kill a node" drill — the lab's Spot workload pool
> means eviction is a *real, expected* event, not a contrived one. Proving graceful reschedule to the
> on-demand platform pool is strong, honest SRE evidence.

## Discipline
- **Modest, honest SLOs** (a met lab target beats a faked 99.99%).
- **Induce on dev first**; a prod Game Day is deliberate + announced.
- **Every Game Day ends in a postmortem + a metric** — an induced failure with no write-up is wasted
  evidence (`evidence-and-proof.md`: a postmortem IS a proof).
- **Don't double-count** the gates: CI proves code, the QA gate proves the live dev service, this proves it
  **under failure** — distinct evidence.

> **HOW to run one → the `run-game-day` skill** (the Detect→…→Postmortem loop, scenario induce-steps, the
> blameless postmortem template). Pulled on demand. (The skill's minicloud specifics — Longhorn/`sdlc_loop`
> — map to Azure disks / Prometheus-on-AKS; the loop itself is portable.)

Related: `cloud-ops.md` (the up/down seam = the DR story), `workload-profiles.md`, `evidence-and-proof.md`
(postmortem = a proof), `qa-gate.md`, `twelve-factor.md` (#9 disposability), ADR-0003 (Spot pool).
