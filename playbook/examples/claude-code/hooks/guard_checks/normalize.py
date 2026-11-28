"""normalize.py: turn a shell command string into simple commands the checks can read.

parse(command, cwd) returns (cmds, heredocs):
  cmds      a list of Cmd(argv, cwd), one per simple command, with wrappers removed
  heredocs  heredoc bodies that are fed to a program (not just written with `cat > file`)

What it handles, because each one was a real bypass of a naive parser:
  * separators: newline ; && || | & and backticks; `( … )` subshells and `$( … )`
  * comments: `# …` to the end of the line (the next line is still parsed)
  * wrappers: VAR=value, env, sudo / doas (with -u USER etc.), nohup, timeout, nice,
    command, exec, time
  * nested shells: bash / sh / zsh / dash -c '…', eval '…', and `bash <<EOF` bodies
  * `cd X` before later commands; `cd` inside `( … )` is undone at the `)`.
    A cd target the hook can't resolve ($VAR, `cd -`) sets cwd to None, meaning unknown.

It is a best-effort reader, not a shell. Quoting inside "$( … )" and many other
constructs are not expanded. See the dispatcher docstring for what that means.
"""

import os
import re
from collections import namedtuple

Cmd = namedtuple("Cmd", "argv cwd")

OPS = set(";&|()\n`")
SHELLS = {"bash", "sh", "zsh", "dash"}
WRAPPERS = {"env", "sudo", "doas", "nohup", "timeout", "nice", "command", "exec", "time"}
# per-wrapper options that take a separate value, e.g. `sudo -u root`, `nice -n 5`
WRAPPER_ARG_OPTS = {
    "sudo": {"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U", "-T"},
    "doas": {"-u", "-C"},
    "env": {"-u", "-C"},
    "nice": {"-n"},
    "timeout": {"-s", "-k"},
}
MAX_DEPTH = 5

HEREDOC = re.compile(
    r"(?P<head>[^\n]*<<-?[ \t]*(?P<q>['\"]?)(?P<tag>\w+)(?P=q)[^\n]*)\n"
    r"(?P<body>.*?)\n[ \t]*(?P=tag)[ \t]*(?:\n|$)",
    re.S,
)


class Op(str):
    """A shell operator token, so a quoted ';' stays an ordinary word."""


def tokenize(s):
    """Split into words and Op tokens. Raises ValueError on an unclosed quote."""
    toks, word, i, n = [], None, 0, len(s)

    def end_word():
        nonlocal word
        if word is not None:
            toks.append(word)
        word = None

    while i < n:
        c = s[i]
        if c == "\\" and i + 1 < n:
            if s[i + 1] != "\n":                       # backslash-newline is a line continuation
                word = (word or "") + s[i + 1]
            i += 2
            continue
        if c in " \t\r":
            end_word()
        elif c == "#" and word is None:                # comment: skip to end of line, keep the newline
            while i < n and s[i] != "\n":
                i += 1
            continue
        elif c in OPS:
            end_word()
            toks.append(Op(c))
        elif c in "'\"":
            j = s.find(c, i + 1) if c == "'" else _dquote_end(s, i + 1)
            if j < 0:
                raise ValueError("unclosed quote")
            body = s[i + 1:j]
            if c == '"':
                body = re.sub(r'\\([$`"\\])', r"\1", body)
            word = (word or "") + body
            i = j + 1
            continue
        else:
            word = (word or "") + c
        i += 1
    end_word()
    return toks


def _dquote_end(s, i):
    while i < len(s):
        if s[i] == "\\":
            i += 2
            continue
        if s[i] == '"':
            return i
        i += 1
    return -1


def unwrap(argv):
    """Drop VAR=value prefixes and wrapper programs (with their options)."""
    i = 0
    while i < len(argv):
        a = argv[i]
        if re.match(r"^[A-Za-z_]\w*=", a):
            i += 1
        elif os.path.basename(a) in WRAPPERS:
            prog = os.path.basename(a)
            i += 1
            while i < len(argv) and argv[i].startswith("-") and argv[i] != "--":
                i += 2 if argv[i] in WRAPPER_ARG_OPTS.get(prog, ()) else 1
            if i < len(argv) and argv[i] == "--":
                i += 1
            if prog == "timeout" and i < len(argv):    # timeout DURATION cmd …
                i += 1
        else:
            break
    return argv[i:]


def resolve_cd(args, cwd):
    target = args[0] if args else "~"
    if target == "-" or "$" in target.replace("$HOME", "").replace("${HOME}", ""):
        return None
    target = os.path.expanduser(target.replace("${HOME}", "~").replace("$HOME", "~"))
    if os.path.isabs(target):
        return os.path.realpath(target)
    return os.path.realpath(os.path.join(cwd, target)) if cwd else None


def split_heredocs(command):
    """Return (command without heredoc bodies, bodies to scan, bodies that are shell scripts)."""
    scan, shell = [], []

    def repl(m):
        head = m.group("head")
        words = unwrap(head.split())
        prog = os.path.basename(words[0]) if words else ""
        if prog in SHELLS:
            shell.append(m.group("body"))
        elif not re.match(r"\s*cat\b[^|]*>", head):   # `cat > file <<EOF` only writes text
            scan.append(m.group("body"))
        return head + "\n"

    return HEREDOC.sub(repl, command), scan, shell


def parse(command, cwd, depth=0):
    stripped, heredocs, shell_bodies = split_heredocs(command)
    try:
        toks = tokenize(stripped)
    except ValueError:                                 # unclosed quote: split on operators only
        toks = [Op(t) if t in OPS else t for t in re.findall(r"[;&|()\n`]|[^\s;&|()`]+", stripped)]
    cmds, cur, stack = [], [], []

    def flush():
        nonlocal cwd
        argv = unwrap(cur)
        cur.clear()
        if not argv:
            return
        prog = os.path.basename(argv[0])
        if prog == "cd":
            cwd = resolve_cd(argv[1:], cwd)
            return
        inner = _inner_script(prog, argv[1:])
        if inner is not None and depth < MAX_DEPTH:
            sub, sub_docs = parse(inner, cwd, depth + 1)
            cmds.extend(sub)
            heredocs.extend(sub_docs)
        cmds.append(Cmd(argv, cwd))

    for t in toks:
        if isinstance(t, Op):
            flush()
            if t == "(":
                stack.append(cwd)
            elif t == ")" and stack:
                cwd = stack.pop()
        else:
            cur.append(t)
    flush()
    for body in shell_bodies:
        if depth < MAX_DEPTH:
            sub, sub_docs = parse(body, cwd, depth + 1)
            cmds.extend(sub)
            heredocs.extend(sub_docs)
    return cmds, heredocs


def _inner_script(prog, args):
    """The script text run by `bash -c '…'` or `eval …`, else None."""
    if prog == "eval":
        return " ".join(args)
    if prog in SHELLS:
        for k, a in enumerate(args):
            if re.match(r"^-[a-zA-Z]*c[a-zA-Z]*$", a):
                rest = [x for x in args[k + 1:] if not x.startswith("-")]
                return rest[0] if rest else None
    return None


# Each case runs through the full hook: (expect_block, tool, input). These are the
# bypasses a naive parser missed; the checks themselves are tested in their modules.
CASES = [
    (True,  "Bash", "ls\nrm -rf ~"),
    (True,  "Bash", "cd repo\nrm -rf ~"),
    (True,  "Bash", "rm -rf ~   # clean up, don't keep"),
    (True,  "Bash", "ls # harmless\nrm -rf ~"),
    (True,  "Bash", "(rm -rf ~)"),
    (True,  "Bash", "echo $(rm -rf ~)"),
    (True,  "Bash", "sudo -u root rm -rf /"),
    (True,  "Bash", "env -i FOO=1 timeout 10 rm -rf /"),
    (True,  "Bash", "bash -c 'rm -rf ~'"),
    (True,  "Bash", "sh -lc \"cd / && rm -rf .\""),
    (True,  "Bash", "eval 'rm -rf ~'"),
    (True,  "Bash", "bash <<EOF\nrm -rf ~\nEOF"),
    (True,  "Bash", "(cd /tmp/agent-scratch) && cd / && rm -rf ."),
    (False, "Bash", "echo 'a; rm -rf ~ is bad'"),
    (False, "Bash", "(cd /tmp/agent-scratch && rm -rf ./run-1)"),
    (False, "Bash", "bash -c 'ls -la'"),
]
