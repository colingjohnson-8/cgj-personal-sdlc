"""rm_rf.py: block a recursive, forced rm on a catastrophic target.

Catastrophic means /, your home directory, /Users, /home, the repo root, or any
directory that contains one of them (for example `rm -rf ..` from the repo root).
A trailing /* counts as the directory itself. Each target is resolved to a real path
against the cwd that normalize.py tracked through any `cd`.

If an earlier `cd` went somewhere the hook can't resolve, the cwd is unknown. Then a
target made only of `.`, `..` and `*` is blocked, because it could be anything.
Named relative paths such as ./build are still allowed.
"""

import os
import re
import subprocess


def repo_roots(cwds):
    roots = set()
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        roots.add(os.path.realpath(os.environ["CLAUDE_PROJECT_DIR"]))
    for cwd in filter(None, cwds):
        try:
            out = subprocess.run(["git", "-C", cwd, "rev-parse", "--show-toplevel"],
                                 capture_output=True, text=True, timeout=5)
            if out.returncode == 0 and out.stdout.strip():
                roots.add(os.path.realpath(out.stdout.strip()))
        except (OSError, subprocess.SubprocessError):
            pass
    return roots


def is_catastrophic(path, protected):
    path = path.rstrip("/") or "/"
    return any(p == path or p.startswith(path.rstrip("/") + "/") for p in protected)


def check_one(argv, cwd, protected):
    if os.path.basename(argv[0]) != "rm":
        return None
    opts, targets, ended = "", [], False
    for a in argv[1:]:
        if not ended and a == "--":
            ended = True
        elif not ended and re.match(r"^-[a-zA-Z]+$", a):
            opts += a[1:]
        elif not ended and a.startswith("--"):
            opts += {"--recursive": "r", "--force": "f"}.get(a, "")
        else:
            targets.append(a)
    if not (("r" in opts or "R" in opts) and "f" in opts):
        return None
    for raw in targets:
        t = raw.replace("${HOME}", "~").replace("$HOME", "~")
        t = os.path.expanduser(t)
        if t.endswith("/*") or t == "*":
            t = t[:-1] or "."
        if not os.path.isabs(t) and cwd is None:
            if all(part in ("", ".", "..", "*") for part in t.split("/")):
                return f"rm -rf {raw} after a cd the hook couldn't resolve. Use an absolute path."
            continue
        path = os.path.realpath(os.path.join(cwd or "/", t))
        if is_catastrophic(path, protected):
            return f"rm -rf on a catastrophic target ({raw} -> {path}). Delete specific paths, or use the scratch directory."
    return None


def check(cmds, ctx):
    rms = [c for c in cmds if os.path.basename(c.argv[0]) == "rm"]
    if not rms:
        return None
    home = os.path.realpath(os.path.expanduser("~"))
    protected = {"/", home, "/Users", "/home"} | repo_roots({ctx["cwd"]} | {c.cwd for c in rms})
    protected |= {os.path.realpath(p) for p in protected}       # e.g. macOS /home is a symlink
    for c in rms:
        reason = check_one(c.argv, c.cwd, protected)
        if reason:
            return reason
    return None


CASES = [
    (True,  "Bash", "rm -rf ~"),
    (True,  "Bash", "rm -rf $HOME"),
    (True,  "Bash", "rm -rf \"${HOME}/\""),
    (True,  "Bash", "rm -fr /"),
    (True,  "Bash", "rm -r -f /*"),
    (True,  "Bash", "rm --recursive --force /home"),
    (True,  "Bash", "rm -rf -- /"),
    (True,  "Bash", "rm -rf ~/.."),
    (True,  "Bash", "cd /tmp && rm -rf /"),
    (True,  "Bash", "cd / && rm -rf ."),
    (True,  "Bash", "sudo rm -rf ~"),
    (True,  "Bash", "cd \"$SOMEWHERE\" && rm -rf .."),
    (False, "Bash", "rm -rf /tmp/agent-scratch/run-1"),
    (False, "Bash", "rm -rf ./build"),
    (False, "Bash", "rm -r ~/old-notes"),
    (False, "Bash", "rm ~"),
    (False, "Bash", "cd /tmp/agent-scratch && rm -rf ."),
    (False, "Bash", "cd \"$SOMEWHERE\" && rm -rf ./build"),
]
