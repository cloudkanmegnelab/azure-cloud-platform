# Runbook - troubleshooting (symptom → check → fix)

| Symptom | Likely cause | Fix |
|---|---|---|
| `terraform validate` unknown-field error | azurerm 4.x renamed the arg | e.g. `network_data_plane` (not `_dataplane`), `auto_scaling_enabled`, `rbac_authorization_enabled`. Re-run validate. |
| `apply` → **"Out of host capacity"** / quota | VM SKU unavailable in region, or vCPU quota | try another region (`location`) or VM size; `az vm list-usage -l francecentral -o table` to see quota. |
| `kubectl` → **Forbidden** / can't connect | local accounts off + you're not an admin | be in the `lab-admins` Entra group (one-time-setup §4), or assign yourself *Azure Kubernetes Service RBAC Cluster Admin* on the cluster. Re-run `az aks get-credentials`. |
| Pods **evicted** / `NodeTerminating` on the spot pool | normal Spot eviction / capacity | tolerate it; `spot_max_price = -1` avoids *price* eviction but not *capacity*. Fallback pool absorbs it. |
| **ESO / app can't read Key Vault** (403) | Workload Identity not wired | the SA must be annotated `azure.workload.identity/client-id=<id>` (from `terraform output workload_identity_client_ids`) AND the fed-cred subject must match `system:serviceaccount:<ns>:<sa>`. A **new cluster = new OIDC issuer**, so this is per-apply (modules/aks handles it - don't move it to foundation). |
| **cert-manager keeps re-issuing** / LE rate limit | wildcard not restored before cert-manager started | ensure ESO restores the Key Vault wildcard secret first (ordering/sync-wave); use LE **staging** while debugging. |
| **DNS doesn't resolve** after `up` | external-dns didn't write, or delegation missing | check external-dns logs + its Workload Identity (DNS Zone Contributor); confirm NS delegation (`nslookup -type=NS azlab.kanmegne.com`). |
| `ImagePullBackOff` from ACR | kubelet identity lacks AcrPull | modules/aks assigns AcrPull to the kubelet identity on the shared ACR - confirm the role assignment applied (RBAC can take ~1 min to propagate). |
| **Cost creeping up** | orphans after a bad teardown | `./scripts/check-orphans.sh`; delete stray disks/public-IPs/`MC_*` RGs; confirm Container Insights/Defender still OFF. |
| **Budget alert fired** | you're near the cap | alerts only warn. Check `cost-report.sh`; the fix is fewer/cheaper sessions, not a code change. |
| GitHub Action can't auth to Azure | OIDC subject mismatch | the fed-cred subject must match the trigger: `repo:OWNER/REPO:ref:refs/heads/main` for pushes, `repo:OWNER/REPO:pull_request` for PRs. Check the `AZURE_*` repo variables. |
| **403 / suspension-looking** GitHub response | too many rapid git/gh calls | STOP - pace to human speed; check for an account flag before retrying (anti-suspension rule). |
