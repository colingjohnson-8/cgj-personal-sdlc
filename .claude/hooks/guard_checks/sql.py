"""sql.py: block SQL that changes every row or drops data.

Blocks DELETE or UPDATE with no WHERE, DROP TABLE / DATABASE / SCHEMA, and TRUNCATE.
It reads each simple command's words (so `psql -c "…"` is covered) and any heredoc
fed to a program (`psql <<SQL`).

To keep false positives down, it skips commands that only print or search text:
echo, printf, grep, rg, and `git commit` / `git tag` messages. Without that, the agent
couldn't write documentation or search code that mentions a dangerous statement.
"""

import os
import re

TEXT_ONLY_PROGRAMS = {"echo", "printf", "grep", "egrep", "fgrep", "rg"}


def text_only(argv):
    prog = os.path.basename(argv[0])
    return prog in TEXT_ONLY_PROGRAMS or (prog == "git" and argv[1:2] in (["commit"], ["tag"]))


def check_text(text):
    for m in re.finditer(r"\bDELETE\s+FROM\b", text, re.I):
        if not re.search(r"\bWHERE\b", text[m.end():].split(";", 1)[0], re.I):
            return "SQL DELETE without a WHERE clause. Add a WHERE (or run it by hand, deliberately)."
    for m in re.finditer(r"\bUPDATE\s+[\w.\"`\[\]]+\s+SET\b", text, re.I):
        if not re.search(r"\bWHERE\b", text[m.end():].split(";", 1)[0], re.I):
            return "SQL UPDATE without a WHERE clause. Add a WHERE (or run it by hand, deliberately)."
    if re.search(r"\bDROP\s+(?:TABLE|DATABASE|SCHEMA)\b", text, re.I):
        return "SQL DROP TABLE / DATABASE / SCHEMA. Run destructive schema changes by hand, deliberately."
    if re.search(r"\bTRUNCATE\s+(?:TABLE\s+)?[\w.\"`\[\]]+", text, re.I):
        return "SQL TRUNCATE. Run destructive data changes by hand, deliberately."
    return None


def check(cmds, ctx):
    texts = [" ".join(c.argv) for c in cmds if not text_only(c.argv)] + ctx.get("heredocs", [])
    for text in texts:
        reason = check_text(text)
        if reason:
            return reason
    return None


CASES = [
    (True,  "Bash", "DELETE FROM users;"),
    (True,  "Bash", "psql -c \"DELETE FROM users\""),
    (True,  "Bash", "psql -c \"UPDATE users SET admin = true\""),
    (True,  "Bash", "mysql -e 'DROP TABLE orders'"),
    (True,  "Bash", "psql -c 'TRUNCATE TABLE audit_log'"),
    (True,  "Bash", "psql <<SQL\nDELETE FROM users;\nSQL"),
    (False, "Bash", "psql -c \"DELETE FROM users WHERE id = 42\""),
    (False, "Bash", "psql -c \"UPDATE users SET admin = false WHERE id = 42\""),
    (False, "Bash", "echo 'never run DELETE FROM users; or rm -rf ~'"),
    (False, "Bash", "rg -n 'DROP TABLE' migrations/"),
    (False, "Bash", "git commit -m \"docs: explain why DROP TABLE is blocked\""),
    (False, "Bash", "cat > notes.md <<'EOF'\nDon't run DELETE FROM users; it has no WHERE.\nEOF"),
]
