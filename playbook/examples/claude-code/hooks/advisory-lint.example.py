#!/usr/bin/env python3
"""advisory-lint.example.py: a write-time lint hook that teaches (playbook ch. 09 §4, ch. 11 §5).

Claude Code runs this as a PostToolUse hook after Write / Edit / MultiEdit. It re-reads the
file that was just written, applies a short list of RULES, and reports what it finds:

  CRITICAL  {"decision": "block", "reason": ...}    the agent is told to fix it before moving on
  WARNING   additionalContext, shown prominently    the agent sees it and should act
  INFO      additionalContext, one line             a nudge

The write has already happened (this is PostToolUse), so nothing is undone. "block" means
the agent can't treat the step as done until it responds to the finding.

Every rule cites the LESSON it enforces. The warning explains the reason, and the rule can be
traced back to the incident that created it. This file is an EXAMPLE: replace the rules with
your own lessons and point `lesson` at your lessons store. Then rename it advisory-lint.py.

Test it:
  python3 advisory-lint.example.py --self-test
  python3 advisory-lint.example.py --check path/to/file.ts   # lint files directly, outside the harness
    --check exit: 0 clean, 1 warnings/info, 2 critical, 3 a file couldn't be read (highest wins)
"""

import fnmatch
import json
import os
import re
import sys

CODE = ["*.js", "*.mjs", "*.cjs", "*.ts", "*.jsx", "*.tsx", "*.py", "*.java", "*.cs", "*.go", "*.rb"]
UI = ["*.html", "*.css", "*.scss", "*.jsx", "*.tsx", "*.vue", "*.svelte"]
TESTS = ["*.test.*", "*.spec.*", "test_*.py", "*_test.py"]
SCRIPTS = ["*.sh", "*.bash", "Makefile", "*.mk", "*.yml", "*.yaml"]

RULES = [
    {
        "id": "focused-test",
        "severity": "CRITICAL",
        "files": TESTS,
        "pattern": r"\b(?:it|describe|test|context)\.only\s*\(|\bf(?:it|describe)\s*\(",
        "message": "A focused test (.only / fit / fdescribe) silently skips the rest of the suite, so a green run proves nothing.",
        "lesson": "docs/lessons/focused-test-skipped-suite.md",
    },
    {
        "id": "error-swallowed-into-boolean",
        "severity": "WARNING",
        "files": CODE,
        "pattern": (r"catch\s*(?:\([^)]*\))?\s*\{\s*return\s+(?:false|null|undefined)\s*;?\s*\}"
                    r"|except[^:\n]*:\s*\n\s*return\s+(?:False|None)\b"),
        "message": "An exception is converted to false/null. The caller can't tell 'failed' from 'nothing to do'. Propagate the real error.",
        "lesson": "docs/lessons/swallowed-errors-in-seed-steps.md",
    },
    {
        "id": "green-for-unresolved",
        "severity": "WARNING",
        "files": UI,
        "pattern": r"(?i)(?:unresolved|pending|open|todo|low[-_ ]?priority)[^\n]{0,60}(?:green|success)",
        "message": "Green means resolved or good. An unresolved or low-priority state must use a neutral color, not green.",
        "lesson": "docs/lessons/never-green-for-unresolved.md",
    },
    {
        "id": "internal-name-in-ui-text",
        "severity": "INFO",
        "files": UI,
        "pattern": r">\s*[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\s*<",
        "message": "Visible text looks like an internal enum (e.g. PENDING_REVIEW). Show a human label instead.",
        "lesson": "docs/lessons/no-internal-names-in-ui.md",
    },
    {
        "id": "cleanup-chained-to-next-step",
        "severity": "WARNING",
        "files": SCRIPTS,
        "pattern": r"\brm\s+-\w*[rR]\w*\b[^\n;]*&&",
        "message": "rm -r is chained with && to the next step. Put cleanup on its own line so a bad pattern can't take the next step down with it.",
        "lesson": "playbook ch. 09 §8",
    },
]

ORDER = {"CRITICAL": 0, "WARNING": 1, "INFO": 2}


def applies(rule, path):
    name = os.path.basename(path)
    return any(fnmatch.fnmatch(name, g) for g in rule["files"])


def lint_text(path, text):
    findings = []
    for rule in RULES:
        if not applies(rule, path):
            continue
        for m in re.finditer(rule["pattern"], text):
            line = text.count("\n", 0, m.start()) + 1
            findings.append((rule, line))
            break                                   # one finding per rule per file is enough to teach
    return sorted(findings, key=lambda f: ORDER[f[0]["severity"]])


def render(path, findings):
    return "\n".join(
        f"[{r['severity']}] {r['id']} at {path}:{line}: {r['message']} (lesson: {r['lesson']})"
        for r, line in findings
    )


def hook_output(path, findings):
    if not findings:
        return None
    text = "advisory-lint:\n" + render(path, findings)
    if any(r["severity"] == "CRITICAL" for r, _ in findings):
        return {"decision": "block", "reason": text}
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}


def main_hook():
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)                                 # advisory: never get in the way on bad input
    path = (event.get("tool_input") or {}).get("file_path")
    if not path or not os.path.isfile(path):
        sys.exit(0)
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        sys.exit(0)
    out = hook_output(path, lint_text(path, text))
    if out:
        print(json.dumps(out))
    sys.exit(0)


SELF_TESTS = [
    # (path, text, expected rule ids)
    ("cart.test.ts", "describe.only('cart', () => {})", {"focused-test"}),
    ("cart.test.ts", "describe('cart', () => {})", set()),
    ("seed.ts", "try { run() } catch (e) { return false; }", {"error-swallowed-into-boolean"}),
    ("seed.py", "try:\n    run()\nexcept Exception:\n    return False\n", {"error-swallowed-into-boolean"}),
    ("seed.ts", "try { run() } catch (e) { throw new SeedError(e) }", set()),
    ("row.css", ".row--unresolved { background: var(--color-success); }", {"green-for-unresolved"}),
    ("row.css", ".row--resolved { background: var(--color-success); }", set()),
    ("badge.html", "<span class=\"badge\">PENDING_REVIEW</span>", {"internal-name-in-ui-text"}),
    ("badge.html", "<span class=\"badge\">Pending review</span>", set()),
    ("deploy.sh", "rm -rf build && ./deploy.sh", {"cleanup-chained-to-next-step"}),
    ("deploy.sh", "rm -rf build\n./deploy.sh", set()),
]


def self_test():
    failed = 0
    for path, text, expected in SELF_TESTS:
        got = {r["id"] for r, _ in lint_text(path, text)}
        ok = got == expected
        failed += not ok
        if not ok:
            print(f"FAIL {path:12} expect {sorted(expected) or 'clean'} got {sorted(got)}")
    print(f"{len(SELF_TESTS) - failed}/{len(SELF_TESTS)} passed")
    return 1 if failed else 0


def main_check(paths):
    worst = 0
    for p in paths:
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                findings = lint_text(p, f.read())
        except OSError as e:
            print(f"advisory-lint: cannot read {p}: {e.strerror}", file=sys.stderr)
            worst = 3
            continue
        if findings:
            print(render(p, findings))
            worst = max(worst, 2 if any(r["severity"] == "CRITICAL" for r, _ in findings) else 1)
    return worst


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    if sys.argv[1:2] == ["--check"]:
        sys.exit(main_check(sys.argv[2:]))
    main_hook()
