# Runbook - one-time setup (do this ONCE, ever)

Stands up the **permanent** base + CI trust. After this, every lab day is just `up.sh`/`down.sh`.
Prereqs: `az`, `terraform >= 1.5`, `gh`, `kubectl`; `az login` to the PAYG subscription.

## 1. Bootstrap the remote-state backend
```bash
cd terraform/bootstrap
cat > terraform.tfvars <<EOF        # gitignored
subscription_id      = "fd0b9d4a-..."
storage_account_name = "stacplatstate$RANDOM"   # must be globally unique, 3-24 lowercase alnum
EOF
terraform init && terraform apply
terraform output backend_config_hint          # note SA / RG / container for the next steps
```

## 2. Apply the foundation
```bash
cd ../foundation
cat > terraform.tfvars <<EOF        # gitignored
subscription_id = "fd0b9d4a-..."
acr_name        = "acrkanmegnelab"            # globally unique
key_vault_name  = "kv-kanmegne-lab"           # globally unique (3-24)
dns_zone_name   = "azlab.kanmegne.com"        # a (sub)domain you control
EOF
terraform init \
  -backend-config="resource_group_name=rg-platform-state" \
  -backend-config="storage_account_name=<bootstrap SA>" \
  -backend-config="container_name=tfstate" \
  -backend-config="key=foundation.tfstate" \
  -backend-config="use_azuread_auth=true"
terraform plan        # review - permanent
terraform apply
```

## 3. Wire GitHub Actions OIDC (zero secrets)
```bash
cd ../foundation
gh variable set AZURE_CLIENT_ID       -R cloudkanmegnelab/azure-cloud-platform -b "$(terraform output -raw github_oidc_client_id)"
gh variable set AZURE_TENANT_ID       -R cloudkanmegnelab/azure-cloud-platform -b "$(terraform output -raw tenant_id)"
gh variable set AZURE_SUBSCRIPTION_ID -R cloudkanmegnelab/azure-cloud-platform -b "fd0b9d4a-..."
# backend state (so lab-up/down/nightly-destroy can init the remote backend in CI):
gh variable set TFSTATE_RESOURCE_GROUP  -R cloudkanmegnelab/azure-cloud-platform -b "rg-platform-state"
gh variable set TFSTATE_STORAGE_ACCOUNT -R cloudkanmegnelab/azure-cloud-platform -b "<bootstrap SA>"
```
These are **variables, not secrets** - `azure/login@v2` exchanges the GitHub OIDC token for an Azure
token; no client secret ever exists. The `lab-up`/`lab-down`/`nightly-destroy`/`cost-report`
workflows go live the moment these vars exist (the `terraform-plan` PR gate already runs without them).

## 4. Grant yourself cluster-admin (local accounts are off)
```bash
# add your user to the lab-admins Entra group created by foundation
az ad group member add --group lab-admins --member-id "$(az ad signed-in-user show --query id -o tsv)"
```

## 5. Delegate DNS to the Azure zone
```bash
az network dns zone show -g rg-platform-foundation -n azlab.kanmegne.com \
  --query nameServers -o tsv
# → add these 4 NS records for `azlab` at your registrar / Cloudflare (DNS-only / grey cloud)
```

## 6. Seed the wildcard TLS cert (issued once, reused daily)
Issue `*.azlab.kanmegne.com` via DNS-01 once, export it, and store it in Key Vault so each morning ESO
restores it **before** cert-manager starts (no daily re-issue → no Let's Encrypt rate limit). Detail in
[session-lifecycle](./session-lifecycle.md) §TLS. (For throwaway testing, the LE **staging** issuer.)

## Done - verify
- [ ] `rg-platform-state`, `rg-platform-foundation`, `rg-ai-tokens` exist; no cluster yet.
- [ ] `gh variable list -R cloudkanmegnelab/azure-cloud-platform` shows the 3 AZURE_* vars.
- [ ] You're a member of `lab-admins`.
- [ ] `nslookup -type=NS azlab.kanmegne.com` returns the Azure name servers.
- [ ] Budgets exist (infra 30 @ 20/25/30; tokens 20). **No cluster running → €0.**
