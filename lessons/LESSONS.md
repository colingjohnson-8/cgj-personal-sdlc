# Lessons

One home for durable lessons. A lesson isn't finished until it ships an **asset**: a CLAUDE.md line,
a checklist item, a permission rule or a hook. Search here before working in an area that has bitten me before.

Format: **Symptom**, **Cause**, **Fix**, **Asset**, **Date**.

---

## L1: Deny rules with `**/` only cover the current project

- **Symptom:** `Read(**/.env)` in the user-level `~/.claude/settings.json` blocked a fake `.env` inside the project, but a `.env` in another folder was still readable.
- **Cause:** a `**/` path pattern is resolved relative to the project. It doesn't mean "anywhere on disk".
- **Fix:** add `Read(//**/.env)` (a leading `//` anchors the pattern at the filesystem root).
- **Asset:** user-level deny rules in `user-claude/settings.json`. Every new deny rule gets tested against a fake file outside the project.
- **Date:** 2026-11-27

## L2: The guard hook ignored PowerShell, and then Windows paths

- **Symptom:** the hook blocked `git push -f origin main` from Bash but allowed the same command from the PowerShell tool. After that was fixed, `Get-Content .\.env` was still allowed.
- **Cause:** the dispatcher only parsed `tool_name == "Bash"`. Its Bash-style parser also reads `\` as an escape, so `.\.env` became `..env`.
- **Fix:** route PowerShell through the parser too, and re-scan the raw PowerShell text with `\` turned into `/` for dotenv reads.
- **Asset:** `SHELL_TOOLS` in `.claude/hooks/block-destructive.py`, plus PowerShell `CASES` in `guard_checks/secrets.py` and `git_push.py` (79/79 self-test).
- **Date:** 2026-11-27
