# Runbook - the daily session (morning up → work → evening down)

The 9h window. ~20-30 min of it is bootstrap - budget for it.

## Morning - bring the lab up
```bash
az account show                                   # right subscription?
./scripts/up.sh primary plateforme                # apply cluster (~5-10 min); briques|ai for other days
az aks get-credentials -g rg-aks-lab-primary -n aks-lab-primary --overwrite-existing
kubectl get nodes                                 # Entra login prompt (device code) the first time
```
Then the platform syncs from Git (Argo CD app-of-apps → `platform/` then `workloads/`). The
**daily-rebuild seams** make it come up clean despite the fresh cluster:
- **DNS** - external-dns writes the new public IP into the permanent Azure DNS zone.
- **TLS** - ESO restores the `*.azlab` wildcard secret from Key Vault **before** cert-manager starts,
  so cert-manager sees a valid cert and does not re-issue.
- **Data** - `seed-restore.sh restore` rehydrates Postgres/Qdrant from the `cluster-data` container.
- **Workload Identity** - annotate each ServiceAccount with its client id:
  `terraform -chdir=terraform/clusters/primary output workload_identity_client_ids`.

Verify ready: `kubectl get pods -A | grep -vE 'Running|Completed'` is empty; the app URL resolves + has TLS.

## Work - the session goal
Do the one roadmap **Done=** goal (S1..S12, see [learning-roadmap](../learning-roadmap.md)). Commit the
artifact (runbook/ADR/dashboard/demo) as you go - that's the portfolio evidence.

## Evening - tear it down
```bash
./scripts/down.sh primary        # dumps data to cluster-data BEFORE destroy, then terraform destroy
./scripts/check-orphans.sh       # must be clean
./scripts/cost-report.sh         # month-to-date + sessions completed
```
`down.sh` refuses to destroy any RG not tagged `layer=ephemeral` - the foundation is safe by
construction. If you forget, **nightly-destroy@21h** runs it for you (which is why the data dump lives
inside both `down.sh` and the nightly job - a forced destroy must never lose data).

## If Spot capacity is 0
Workloads land on the on-demand **fallback** pool (0→1). It's last-resort because the cluster
autoscaler's **priority expander** prefers the Spot pool. Nothing to do; just note it costs a bit more
that day. Don't put critical state on Spot.
