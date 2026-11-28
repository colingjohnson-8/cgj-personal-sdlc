"""secrets.py: block hardcoded credentials, and shell reads of dotenv files.

1. Credential patterns are matched on the raw command text and on the content of
   file writes (Write / Edit / MultiEdit). `key = "long literal"` matches;
   ${VARS}, <placeholders> and short values don't.
2. The settings file denies the Read tool on .env files, but that rule doesn't see
   `cat .env` run through the shell. This check is the backstop: a program that
   prints file contents (cat, head, grep, …) given a .env or .env.* file is blocked.
   Template files (.env.example, .env.sample, .env.template) are allowed.

Patterns are examples. Add the token formats your own stack uses.
"""

import os
import re

CREDENTIAL_PATTERNS = [
    re.compile(r"""(?i)(?:api[_-]?key|secret|password|passwd|token)\s*[=:]\s*['"][A-Za-z0-9]{16,}['"]"""),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),                          # AWS access key id
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),                # GitHub token
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
]
DUMP_PROGRAMS = {"cat", "less", "more", "head", "tail", "bat", "tac", "nl", "grep", "rg",
                 "sed", "awk", "strings", "xxd", "od", "base64",
                 # PowerShell readers (compared lower-case; PowerShell is case-insensitive)
                 "get-content", "gc", "type", "select-string", "sls", "format-hex"}
DOTENV = re.compile(r"^\.env(\.(?!example$|sample$|template$)[\w.-]+)?$")


def find_credential(text):
    return any(p.search(text) for p in CREDENTIAL_PATTERNS)


def check(cmds, ctx):
    if ctx.get("command") and find_credential(ctx["command"]):
        return "hardcoded credential in the command. Read it from the environment or a secrets store instead."
    for path, text in ctx.get("writes", []):
        if find_credential(text):
            return f"hardcoded credential in {path}. Read it from the environment or a secrets store instead."
    if ctx.get("tool") == "PowerShell":
        # The Bash-style splitter treats "\" as an escape, so `.\.env` would become
        # `..env`. Re-scan the raw PowerShell text with backslashes turned into "/".
        for seg in re.split(r"[;|\n]", ctx.get("command", "")):
            toks = seg.replace("\\", "/").split()
            if toks and toks[0].lower() in DUMP_PROGRAMS:
                for a in toks[1:]:
                    if DOTENV.match(os.path.basename(a.strip("'\""))):
                        return f"reading {a} would print secrets into the transcript. Load it into the environment instead."
    for c in cmds:
        if os.path.basename(c.argv[0]).lower() in DUMP_PROGRAMS:
            for a in c.argv[1:]:
                if DOTENV.match(os.path.basename(a)):
                    return f"reading {a} would print secrets into the transcript. Load it into the environment instead."
    return None


CASES = [
    (True,  "Bash", "curl -H 'x' -d 'api_key=\"A1b2C3d4E5f6G7h8I9j0\"' https://example.com"),
    (True,  "Write", {"file_path": "config.py", "content": "API_KEY = \"A1b2C3d4E5f6G7h8I9j0\"\n"}),
    (True,  "Edit", {"file_path": "config.py", "old_string": "x", "new_string": "token: 'A1b2C3d4E5f6G7h8I9j0'"}),
    (True,  "Bash", "cat .env"),
    (True,  "Bash", "grep KEY ./app/.env.local"),
    (False, "Write", {"file_path": "config.py", "content": "API_KEY = os.environ[\"API_KEY\"]\n"}),
    (False, "Bash", "cat .env.example"),
    (False, "Bash", "cp .env.example .env"),
    (True,  "PowerShell", "Get-Content .env"),
    (True,  "PowerShell", "gc -Path ./app/.env.local"),
    (True,  "PowerShell", "Select-String KEY .env"),
    (True,  "PowerShell", "Get-Content .\\.env"),
    (True,  "PowerShell", "type C:\\Users\\me\\proj\\.env.local"),
    (True,  "PowerShell", "Set-Location C:\\proj; gc '.\\.env'"),
    (False, "PowerShell", "Get-Content .env.example"),
    (False, "PowerShell", "Get-Content .\\.env.example"),
]
