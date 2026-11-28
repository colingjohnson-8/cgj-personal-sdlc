#!/usr/bin/env python3
"""block-destructive.py: a deterministic pre-execution guardrail (playbook ch. 09 §3).

Claude Code runs this as a PreToolUse hook. It reads the tool call as JSON on stdin:
    {"tool_name": "Bash", "tool_input": {"command": "..."}, "cwd": "...", ...}
and exits 2 with a one-line reason on stderr to BLOCK the call. Exit 0 means allow.

How it works:
  1. guard_checks/normalize.py splits a Bash command into simple commands. It handles
     newlines, comments, ( … ), wrappers like sudo / env / timeout, bash -c '…', and cd.
  2. Each module in ENABLED looks at the result and returns a reason to block, or None:
       git_push   force-push to a protected branch (PLAYBOOK_PROTECTED, default "main master")
       rm_rf      rm -rf on /, ~, /Users, /home, the repo root, or a directory above them
       sql        DELETE / UPDATE without WHERE, DROP TABLE / DATABASE, TRUNCATE
       secrets    hardcoded credentials in commands and file writes; `cat .env` and similar
     To drop a check, remove it from ENABLED. To add one, copy a module: export
     check(cmds, ctx) and CASES, then list it here.

Exit codes: 2 = block. 1 = the input wasn't JSON (a harness glitch, so it allows and
the user sees the error). Any other error inside a check blocks (fail closed).

Limits: this is a best-effort tripwire for an agent's honest mistakes, not a security
boundary. A shell is too flexible to parse completely, and a determined caller can get
around any pattern list. Keep the git-side guardrails behind it: the pre-push hook and
server-side branch protection (ch. 09 §1 and §5).

Test it before you trust it (ch. 06 §4):
  python3 block-destructive.py --self-test        # prints failures and an N/N line
  echo '{"tool_name":"Bash","tool_input":{"command":"git push -f origin main"}}' \
    | python3 block-destructive.py; echo "exit=$?"  # expect exit=2

Alternative output: instead of exit 2, a hook can print this JSON and exit 0:
  {"hookSpecificOutput": {"hookEventName": "PreToolUse",
   "permissionDecision": "deny", "permissionDecisionReason": "<reason>"}}
Both block. Exit 2 is simpler and easy to port to other harnesses. The JSON form also
allows "ask" (pause for a human) in place of "deny".
"""

import json
import os
import sys

from guard_checks import git_push, normalize, rm_rf, secrets, sql

ENABLED = [git_push, rm_rf, sql, secrets]
SHELL_TOOLS = ("Bash", "PowerShell")


def check(event):
    """Return a block reason for one tool call, or None to allow it."""
    tool = event.get("tool_name", "")
    inp = event.get("tool_input") or {}
    cwd = event.get("cwd") or os.getcwd()
    ctx = {"tool": tool, "cwd": cwd, "command": "", "heredocs": [], "writes": []}
    cmds = []
    # PowerShell (Windows): parsed with the same best-effort splitter. git, gh and the
    # dotenv-read checks look the same in both shells. (Local adaptation, see README.)
    if tool in SHELL_TOOLS:
        ctx["command"] = inp.get("command", "")
        cmds, ctx["heredocs"] = normalize.parse(ctx["command"], cwd)
    elif tool == "Write":
        ctx["writes"] = [(inp.get("file_path", "the file"), inp.get("content", ""))]
    elif tool == "Edit":
        ctx["writes"] = [(inp.get("file_path", "the file"), inp.get("new_string", ""))]
    elif tool == "MultiEdit":
        ctx["writes"] = [(inp.get("file_path", "the file"), e.get("new_string", ""))
                         for e in inp.get("edits", [])]
    for module in ENABLED:
        reason = module.check(cmds, ctx)
        if reason:
            return reason
    return None


def self_test():
    cases = [c for m in [normalize] + ENABLED for c in m.CASES]
    failed = 0
    for expect, tool, inp in cases:
        tool_input = {"command": inp} if tool in SHELL_TOOLS else inp
        why = check({"tool_name": tool, "tool_input": tool_input, "cwd": "/tmp"})
        if bool(why) != expect:
            failed += 1
            label = "block" if expect else "allow"
            print(f"FAIL expect {label}: {inp!r}" + (f"  ({why})" if why else ""))
    print(f"{len(cases) - failed}/{len(cases)} passed")
    return 1 if failed else 0


def main():
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    try:
        event = json.load(sys.stdin)
    except ValueError as e:
        print(f"block-destructive: could not parse hook input ({e}); allowing", file=sys.stderr)
        sys.exit(1)
    try:
        reason = check(event)
    except Exception as e:  # noqa: BLE001 - a broken check must not silently allow
        print(f"blocked by block-destructive.py: internal error ({type(e).__name__}: {e}); "
              "failing closed", file=sys.stderr)
        sys.exit(2)
    if reason:
        print(f"blocked by block-destructive.py: {reason}", file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
