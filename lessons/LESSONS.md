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

## L3: App data lived only in browser storage, so "moving" the app reset it

- **Symptom:** after moving the Student Dashboard from a Claude design artifact toward Claude/Claude Code, updated deadlines reverted to the original import, and finished assignments showed as incomplete.
- **Cause:** all of the app's data was in browser `localStorage` (key `sd.v2`), which belongs to one page address. A copy or a new host starts with empty storage, so the code fell back to its built-in `seed()` data. There was no export, so the edits existed only in that one browser.
- **Fix:** rescue the data from the original browser, add export/import, and keep a versioned data snapshot. Back up data and verify the backup before any move.
- **Asset:** a "Data & state" section in `project-template/CLAUDE.md` (where data lives, how it's backed up, back up before migrations, ask first before changing storage keys, schemas or seed data), and "Data rollback" in `project-template/docs/REVERT.md`.
- **Date:** 2026-11-27

## L4: PowerShell `-match` / `-notmatch` ignore case

- **Symptom:** `new-project.ps1 -Name Bad_Name` passed the lowercase-only name check and created a real public repo.
- **Cause:** PowerShell's `-match` and `-notmatch` are case-insensitive by default.
- **Fix:** use `-cmatch` / `-cnotmatch` for case-sensitive checks. Found by the negative control, not by reading the code.
- **Asset:** the name check in `scripts/new-project.ps1` uses `-cnotmatch` and cites this lesson. Always run the "must refuse" cases before trusting a script.
- **Date:** 2026-11-27
