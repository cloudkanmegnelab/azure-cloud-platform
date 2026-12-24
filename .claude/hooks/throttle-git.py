#!/usr/bin/env python3
"""PreToolUse throttle for git/gh — the anti-burst guard (GitHub account-suspension prevention).

WHY: a rapid burst of `git push` + `gh pr create` + `gh pr merge` across repos in minutes **suspended the
owner's GitHub account** with no warning (memory feedback_throttle_git_automation). The advisory rule
(ci-registry.md) wasn't enough on its own, so this is the deterministic layer it names as the follow-up.

HOW: stateful rate-limit. Each sensitive git/gh op logs a timestamp to a /tmp file; when the count within a
rolling window exceeds the threshold, the NEXT op is blocked (exit 2) with a "pause + space out + confirm"
message. A single normal PR cycle (push -> pr create -> pr merge = 3 ops) stays under the limit; a
multi-repo sweep trips it.

Design (matches guard-bash.py): FAIL-OPEN on any error; FIRST-TOKEN dispatch so `grep "git push"` is not
counted; narrow (only genuinely-sensitive write ops). Only blocked ops are NOT logged, so the window
reflects real ops and clears naturally once they age out -- it can't permanently wedge.
"""
import json
import os
import re
import sys
import tempfile
import time

_SOURCE = ".claude/hooks/throttle-git.py"
WINDOW = 180          # rolling window, seconds
MAX_OPS = 5           # allow up to 5 sensitive ops / window; the 6th pauses (1 PR cycle = ~3)
STATE = os.path.join(tempfile.gettempdir(), ".claude-git-throttle.log")

SENSITIVE = [
    re.compile(r"^git\s+push\b"),
    re.compile(r"^gh\s+pr\s+(?:create|merge)\b"),
    re.compile(r"^gh\s+release\s+create\b"),
    re.compile(r"^gh\s+repo\s+create\b"),
]


def is_sensitive(cmd: str) -> bool:
    """First-token dispatch per segment, so a mere mention (grep/echo) is not counted."""
    for seg in re.split(r"(?:&&|\|\||[;\n|])", cmd):
        seg = seg.strip()
        if not seg:
            continue
        m = re.match(r"([\w./-]+)", seg)
        first = m.group(1).split("/")[-1] if m else ""
        if first not in ("git", "gh"):
            continue
        for pat in SENSITIVE:
            if pat.search(seg):
                return True
    return False


def main() -> None:
    try:
        data = json.load(sys.stdin)
        cmd = (data.get("tool_input") or {}).get("command", "")
    except Exception:
        sys.exit(0)  # fail-open
    if not isinstance(cmd, str) or not cmd.strip() or not is_sensitive(cmd):
        sys.exit(0)
    try:
        now = time.time()
        recent = []
        if os.path.exists(STATE):
            with open(STATE) as f:
                for line in f:
                    try:
                        t = float(line.strip())
                    except ValueError:
                        continue
                    if now - t < WINDOW:
                        recent.append(t)
        if len(recent) >= MAX_OPS:
            # do NOT log this blocked attempt -> the window stays truthful and clears on its own.
            sys.stderr.write(
                f"BLOCKED by {_SOURCE}\n"
                f"Anti-burst: {len(recent)} git/gh write operations in the last {WINDOW}s "
                f"(limit {MAX_OPS}). A rapid push/PR/merge burst SUSPENDED the owner's GitHub account "
                f"before (feedback_throttle_git_automation). STOP: batch into fewer PRs, space merges "
                f"out to human pace, and confirm with the owner before continuing. Wait for the window "
                f"to clear (~{WINDOW}s) or have the owner run this op directly with `!`.\n")
            sys.exit(2)
        recent.append(now)
        with open(STATE, "w") as f:
            f.write("\n".join(str(t) for t in recent) + "\n")
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
    sys.exit(0)


if __name__ == "__main__":
    main()
