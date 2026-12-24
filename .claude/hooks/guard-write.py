#!/usr/bin/env python3
"""PreToolUse guard for Write/Edit/MultiEdit (Azure lab edition) -- keeps secrets and forbidden
files out of the tree deterministically.

FAIL-OPEN on any parse error (exit 0). Blocks (exit 2) when the incoming content carries literal
secret material, or the target path is one that must never be hand-edited / committed.

What it blocks + why (each maps to a rule in ../rules):
  1. Literal secret material in new content -- private keys, AWS/Azure keys, Vault/GitHub/Slack/GitLab
     tokens, Azure storage AccountKey=. Secrets go to Key Vault -> ESO, never committed (cloud-ops.md).
  2. Writing anything under `.git/`.
  3. Creating a `CLAUDE.md` inside this repo -- durable context goes in .claude/rules/*.md or AGENTS.md.
  4. Creating application source code (`*.py`/`*.go`) outside the sanctioned tooling dirs. This repo is
     DEPLOYMENT CONFIG ONLY (ADR-0005 / conventions.md) -- app source lives in the product's own repo
     (retrieva-app, ktayl-core, ...). `.ts` is NOT guarded (website/ is a legit Docusaurus TS site).
"""

import json
import os
import re
import sys

_SOURCE = ".claude/hooks/guard-write.py"

SECRET_PATTERNS = [
    (
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----"),
        "a PRIVATE KEY",
    ),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "an AWS access key id"),
    (re.compile(r"\bhv[sb]\.[A-Za-z0-9_-]{20,}"), "a Vault token"),
    (re.compile(r"\bghp_[A-Za-z0-9]{36}\b"), "a GitHub personal access token"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{50,}"), "a GitHub fine-grained PAT"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"), "a Slack token"),
    (re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}"), "a GitLab PAT"),
    (re.compile(r"\bAccountKey=[A-Za-z0-9+/=]{40,}"), "an Azure Storage account key"),
]

PATH_GIT = re.compile(r"(^|/)\.git/")

_PROJECT_DIR = os.environ.get("CLAUDE_PROJECT_DIR", "")
# This repo holds deployment config, not app source. Only these dirs may hold tooling code here.
_CODE_EXT = (".py", ".go")
_CODE_ALLOWED_PREFIXES = (
    "scripts/",
    ".claude/",
    ".github/",
    "terraform/",
    "platform/",
    "workloads/",
    "gitops/",
    "website/",
    "docs/",
)


def repo_rel(path: str) -> str:
    """Best-effort repo-relative, forward-slashed path; '' if it can't be resolved."""
    if not path:
        return ""
    p = path
    if _PROJECT_DIR:
        root = _PROJECT_DIR.rstrip("/") + "/"
        if p.startswith(root):
            p = p[len(root) :]
        elif os.path.isabs(p):
            return ""
    return p.lstrip("/")


def block(msg: str) -> None:
    sys.stderr.write(f"BLOCKED by {_SOURCE}\n" + msg + "\n")
    sys.exit(2)


def incoming_text(tool_input: dict) -> str:
    chunks = []
    if isinstance(tool_input.get("content"), str):
        chunks.append(tool_input["content"])  # Write
    if isinstance(tool_input.get("new_string"), str):
        chunks.append(tool_input["new_string"])  # Edit
    for e in tool_input.get("edits", []) or []:  # MultiEdit
        if isinstance(e, dict) and isinstance(e.get("new_string"), str):
            chunks.append(e["new_string"])
    return "\n".join(chunks)


def main() -> None:
    try:
        data = json.load(sys.stdin)
        ti = data.get("tool_input") or {}
        path = ti.get("file_path", "") or ""
    except Exception:
        sys.exit(0)
    try:
        if PATH_GIT.search(path):
            block("Refusing to write under .git/.")
        if path.rstrip("/").split("/")[-1] == "CLAUDE.md":
            block(
                "CLAUDE.md must NEVER live in a committed repo. Put durable context in "
                ".claude/rules/*.md or AGENTS.md instead."
            )

        rel = repo_rel(path)
        is_creation = bool(path) and not os.path.exists(path)
        if (
            rel
            and is_creation
            and rel.endswith(_CODE_EXT)
            and not rel.startswith(_CODE_ALLOWED_PREFIXES)
        ):
            block(
                "azure-cloud-platform is DEPLOYMENT CONFIG ONLY (ADR-0005) -- application source "
                f"(a {os.path.splitext(rel)[1]} file) belongs in the product's OWN repo "
                "(retrieva-app, ktayl-core, ...). Only scripts/, .claude/, .github/ and the IaC/"
                "platform dirs may hold tooling code here."
            )

        text = incoming_text(ti)
        for pat, label in SECRET_PATTERNS:
            if pat.search(text):
                block(
                    f"Refusing to write {label} into a file. Secrets go to Key Vault -> ESO "
                    f"(ExternalSecret) or CI OIDC -- never committed content (cloud-ops.md)."
                )
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
    sys.exit(0)


if __name__ == "__main__":
    main()
