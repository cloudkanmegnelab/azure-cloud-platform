#!/usr/bin/env python3
"""PreToolUse guard for Bash — the deterministic layer behind advisory rules (Azure lab edition).

Blocks (exit 2) a small, high-value set of unambiguously-dangerous or policy-forbidden commands, and
stays out of the way otherwise (exit 0).

Design principles (keep when extending):
  * FAIL-OPEN. Any parse error / unexpected shape -> exit 0 (never wedge the agent).
  * FIRST-TOKEN dispatch per shell segment, so `grep "az group delete"` or an echo that merely
    *mentions* a dangerous command is NOT blocked -- only the real invocation is.
  * NARROW patterns -> near-zero false positives on normal lab work (az login, az aks get-credentials,
    terraform plan, ./scripts/up.sh, git on feature branches).

What it blocks + why (each maps to a rule in ../rules):
  1. `rm -rf` of a catastrophic root (/, /*, ~, $HOME, .., .) -- irreversible.
  2. force-push to main/master -- trunk is protected (branch strategy / cloud-ops.md golden rule 5).
  3. destroying the PERMANENT foundation -- `az group delete` / `terraform destroy` touching a
     `rg-platform-*` RG (foundation is sacred -- cloud-ops.md). The sanctioned teardown is
     `./scripts/down.sh` which verifies `layer=ephemeral` and refuses the foundation.
  4. a RAW `terraform destroy` -- route through `./scripts/down.sh` (dumps data first, verifies the
     layer tag). Agent-blocked; the owner may run the documented exception directly.
  5. `az aks delete` -- cluster teardown goes through `down.sh`, not an ad-hoc delete (leaks MC_* RGs).
  6. `kubectl delete namespace|ns` -- dropping a namespace is catastrophic; namespaces are GitOps-managed.
  7. manual ArgoCD mutation (`argocd app sync|rollback|patch|set`) -- deploys move via a PR -> Argo
     auto-sync, never a manual mutation (GitOps discipline).
  8. piping a network fetch straight into a shell (`curl ... | sh`) -- supply-chain.
  9. `git add ... CLAUDE.md` -- CLAUDE.md must NEVER be committed (durable context goes in .claude/).
"""

import json
import re
import sys

_SOURCE = ".claude/hooks/guard-bash.py"


def block(msg: str) -> None:
    sys.stderr.write(f"BLOCKED by {_SOURCE}\n" + msg + "\n")
    sys.exit(2)


def segments(command: str):
    """Split a compound command into segments and yield (first_token, segment)."""
    parts = re.split(r"(?:&&|\|\||[;\n|])", command)
    for seg in parts:
        seg = seg.strip()
        if not seg:
            continue
        m = re.match(r"([\w./-]+)", seg)
        first = m.group(1).split("/")[-1] if m else ""
        yield first, seg


# require an -r/-f flag, then a *standalone* catastrophic target (root, home, cwd, parent).
DANGEROUS_RM_TARGET = re.compile(
    r"\brm\b(?=.*\s-\w*[rf]\w*\b).*\s(/\*|/|~/|~|\$HOME|\.\.|\.)(\s|$)"
)
FORCE = re.compile(r"(?:^|\s)(?:-f|--force)(?:\s|$)")
MAINISH = re.compile(r"\b(main|master)\b")
CURL_PIPE_SH = re.compile(r"\b(?:curl|wget)\b[^|]*\|\s*(?:sudo\s+)?(?:bash|sh|zsh)\b")
GIT_ADD_CLAUDEMD = re.compile(r"^git\s+add\b.*\bCLAUDE\.md\b")
KUBECTL_NS_DEL = re.compile(r"^kubectl\b.*\bdelete\b.*\b(namespace|ns)\b")
ARGOCD_MUT = re.compile(r"^argocd\s+app\s+(sync|rollback|patch|set)\b")

# Azure / Terraform teardown of the permanent foundation.
FOUNDATION_RG = re.compile(r"\brg-platform-(?:state|foundation)\b|\brg-ai-tokens\b")
AZ_GROUP_DELETE = re.compile(r"^az\s+group\s+delete\b")
AZ_AKS_DELETE = re.compile(r"^az\s+aks\s+delete\b")
TF_DESTROY = re.compile(r"^terraform\s+(?:.*\s)?destroy\b")
# Billable-spend starters — refused for the AGENT (a session is the owner's call; EUR0 until chosen).
TF_APPLY = re.compile(r"^terraform\s+(?:.*\s)?apply\b")
AZ_BILLABLE_CREATE = re.compile(r"^az\s+(?:aks|group|vm)\s+create\b")
UP_SH = re.compile(r"\bup\.sh\b")


def check(cmd: str) -> None:
    # whole-command pattern (spans a pipe)
    if CURL_PIPE_SH.search(cmd):
        block(
            "Piping a network fetch into a shell is forbidden (supply-chain). "
            "Download, inspect, then run."
        )

    for first, seg in segments(cmd):
        if first == "rm" and DANGEROUS_RM_TARGET.search(seg):
            block(
                "`rm -rf` of a root/home/parent path is irreversible and refused. "
                "Delete a specific subpath instead."
            )
        if first == "git":
            if (
                re.match(r"^git\s+push\b", seg)
                and FORCE.search(seg)
                and MAINISH.search(seg)
            ):
                block(
                    "Force-pushing to main/master is refused -- trunk is protected "
                    "(branch strategy). Open a PR from a feature branch."
                )
            if GIT_ADD_CLAUDEMD.search(seg):
                block(
                    "CLAUDE.md must NEVER be committed. Put durable context in "
                    ".claude/rules/*.md or AGENTS.md instead."
                )
        if first == "az":
            if AZ_GROUP_DELETE.search(seg) and FOUNDATION_RG.search(seg):
                block(
                    "Refusing to delete a PERMANENT foundation RG (rg-platform-* / rg-ai-tokens). "
                    "Foundation is sacred (cloud-ops.md). Cluster teardown is `./scripts/down.sh`, "
                    "which only destroys RGs tagged layer=ephemeral."
                )
            if AZ_AKS_DELETE.search(seg):
                block(
                    "`az aks delete` is refused -- cluster teardown goes through `./scripts/down.sh` "
                    "(dumps data first, verifies the ephemeral tag, sweeps orphans). An ad-hoc "
                    "delete leaks the MC_* node RG + disks/IPs."
                )
            if AZ_BILLABLE_CREATE.search(seg):
                block(
                    "Creating billable Azure infra (`az aks|group|vm create`) is refused for the AGENT. "
                    "Everything is created by Terraform and a session is the owner's call "
                    "(cloud-ops.md: portal/CLI = read-only; no spend until a session is chosen). "
                    "The owner starts a session with `./scripts/up.sh` directly, e.g. via `!`."
                )
        if first == "terraform":
            if TF_DESTROY.search(seg):
                if FOUNDATION_RG.search(seg):
                    block(
                        "Refusing `terraform destroy` touching the permanent foundation. "
                        "The foundation survives every session (cloud-ops.md)."
                    )
                block(
                    "Raw `terraform destroy` is refused -- route cluster teardown through "
                    "`./scripts/down.sh primary` (it dumps data first and verifies layer=ephemeral). "
                    "If this is the documented exception, the owner runs it directly, outside the agent."
                )
            if TF_APPLY.search(seg):
                block(
                    "`terraform apply` is refused for the AGENT -- it starts BILLABLE infra. The rule "
                    "is 'no terraform apply without the owner; cost stays EUR0 until a session is "
                    "chosen' (cloud-ops.md / agent-finops.md). The owner runs "
                    "`./scripts/up.sh <cluster> <profile>` (or the apply) directly, e.g. via `!`."
                )
        if (first == "up.sh") or (first in ("bash", "sh", "zsh") and UP_SH.search(seg)):
            block(
                "`up.sh` starts a BILLABLE session and is refused for the AGENT (cloud-ops.md: a "
                "session is the owner's call; EUR0 until chosen). The owner runs "
                "`./scripts/up.sh <cluster> <profile>` directly, e.g. via `!`. `down.sh` / "
                "`check-orphans.sh` are NOT blocked -- teardown is encouraged."
            )
        if first == "kubectl" and KUBECTL_NS_DEL.search(seg):
            block(
                "`kubectl delete namespace` is refused (catastrophic). Namespaces are "
                "GitOps-managed; remove via the manifest + a PR."
            )
        if first == "argocd" and ARGOCD_MUT.search(seg):
            block(
                "Manual ArgoCD mutation is refused. Deploys move via a Git change -> Argo CD "
                "auto-sync, never a manual sync/rollback/patch/set (GitOps discipline)."
            )
        if first == "ssh":
            q = re.search(r'"([^"]*)"|\'([^\']*)\'', seg)
            if q:
                inner = q.group(1) or q.group(2) or ""
                for ifirst, iseg in segments(inner):
                    if ifirst == "rm" and DANGEROUS_RM_TARGET.search(iseg):
                        block("`rm -rf` of a root/home path over ssh is refused.")
                    if ifirst == "kubectl" and KUBECTL_NS_DEL.search(iseg):
                        block(
                            "`kubectl delete namespace` over ssh is refused (catastrophic)."
                        )


def main() -> None:
    try:
        data = json.load(sys.stdin)
        cmd = (data.get("tool_input") or {}).get("command", "")
    except Exception:
        sys.exit(0)  # fail-open
    if not isinstance(cmd, str) or not cmd.strip():
        sys.exit(0)
    try:
        check(cmd)
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
    sys.exit(0)


if __name__ == "__main__":
    main()
