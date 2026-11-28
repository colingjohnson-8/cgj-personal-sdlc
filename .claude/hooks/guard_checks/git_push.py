"""git_push.py: block a force-push to a protected branch.

Force means -f, --force, --force-with-lease[=…], a combined short flag such as -fu,
or a `+ref` refspec. `--mirror` is always blocked: it force-overwrites every ref.
A bare `git push -f`, or a refspec of HEAD, pushes the current branch, so the check
asks git which branch that is. If it can't tell (detached HEAD, unknown cwd), it blocks.

Configuration: PLAYBOOK_PROTECTED, space-separated branch names (default "main master").
"""

import os
import re
import subprocess

PROTECTED = set(os.environ.get("PLAYBOOK_PROTECTED", "main master").split())
GIT_GLOBAL_ARG_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
PUSH_ARG_OPTS = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}


def current_branch(cwd):
    if not cwd:
        return None
    try:
        out = subprocess.run(["git", "-C", cwd, "symbolic-ref", "--quiet", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() if out.returncode == 0 and out.stdout.strip() else None
    except (OSError, subprocess.SubprocessError):
        return None


def check_one(argv, cwd):
    if os.path.basename(argv[0]) != "git":
        return None
    i = 1
    while i < len(argv) and argv[i].startswith("-"):            # git -C dir -c k=v push …
        if argv[i] == "-C" and i + 1 < len(argv) and cwd:
            cwd = os.path.join(cwd, argv[i + 1])
        i += 2 if argv[i] in GIT_GLOBAL_ARG_OPTS else 1
    if i >= len(argv) or argv[i] != "push":
        return None
    rest, positional, force, k = argv[i + 1:], [], False, 0
    while k < len(rest):
        a = rest[k]
        if a == "--mirror":
            return "git push --mirror overwrites every ref on the remote, protected branches included."
        if a in ("-f", "--force", "--force-with-lease") or a.startswith("--force-with-lease="):
            force = True
        elif re.match(r"^-[a-zA-Z]+$", a) and "f" in a:
            force = True
        elif a in PUSH_ARG_OPTS:
            k += 1
        elif not a.startswith("-"):
            positional.append(a)
        k += 1
    refspecs = positional[1:]                                   # positional[0] is the remote
    force = force or any(r.startswith("+") for r in refspecs)
    if not force:
        return None
    if "--all" in rest or "--branches" in rest:
        return "force-push of --all branches includes protected ones. Push one named branch instead."
    targets = set()
    for r in refspecs or ["HEAD"]:                              # no refspec pushes the current branch
        dst = r.lstrip("+").split(":", 1)[-1].replace("refs/heads/", "")
        if dst == "HEAD":
            dst = current_branch(cwd)
            if dst is None:
                return "force-push of HEAD, and the hook can't tell which branch that is. Name the branch explicitly."
        targets.add(dst)
    hit = targets & PROTECTED
    if hit:
        return f"force-push to protected branch '{sorted(hit)[0]}'. Push a new branch and open a PR instead."
    return None


def check(cmds, ctx):
    for c in cmds:
        reason = check_one(c.argv, c.cwd)
        if reason:
            return reason
    return None


# (expect_block, tool, input), run through the full hook with cwd=/tmp (not a git repo)
CASES = [
    (True,  "Bash", "git push --force origin main"),
    (True,  "Bash", "git push -f origin main"),
    (True,  "Bash", "git push -fu origin main"),
    (True,  "Bash", "git push origin +main"),
    (True,  "Bash", "git push --force-with-lease origin HEAD:master"),
    (True,  "Bash", "git push origin +feature:refs/heads/main"),
    (True,  "Bash", "git -C . push -f origin main"),
    (True,  "Bash", "git push -f origin HEAD"),
    (True,  "Bash", "git push -f"),
    (True,  "Bash", "git push --mirror origin"),
    (False, "Bash", "git push origin main"),
    (False, "Bash", "git push origin owner/feat/x"),
    (False, "Bash", "git push --force origin owner/feat/x"),
    (False, "Bash", "git push -o ci.skip origin owner/feat/x"),
    (True,  "PowerShell", "git push --force origin main"),
    (True,  "PowerShell", "Set-Location C:/repo; git push -f origin main"),
    (False, "PowerShell", "git push -u origin feat/x"),
]
