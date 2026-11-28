# __NAME__: CLAUDE.md

__DESCRIPTION__
Windows laptop, PowerShell + Git Bash. Use `python`, not `python3`.

## Commands
- Check (lint + tests): `<fill in, e.g. npm test / pytest>`. Run before every commit.
- Run locally: `<fill in>`
- Guard self-test: `python .claude/hooks/block-destructive.py --self-test`
- `git config core.hooksPath` must print `.githooks`. If it prints nothing, stop and say so.

## Data & state (read before any migration, refactor, or move)
- Where the live data lives: `<fill in: e.g. browser localStorage key "x", data/*.json, a DB>`
- How to back it up: `<fill in>`. Back it up AND verify the backup before any move, rename,
  storage-key change, or schema change. Code lives in git; data must too (or have its own backup).
- Never change a storage key, schema, or seed/default data without a migration plan in the kickoff header.

## Before any non-trivial task
1. Kickoff header: Target / Done means / Constraints / Verification. *Done means* is a check that could fail.
2. List assumptions. Use plan mode; don't edit until the plan is approved.

## Source control
- Never commit to `main`. Branch `type/topic` (feat, fix, docs, chore, refactor, test, spike) from a fresh `origin/main`.
- Stage explicit paths (no `git add -A`). Check `git rev-parse --abbrev-ref HEAD` before each commit.
- Conventional Commits. PR via `gh pr create` with the check output pasted in. Squash-merge.
- Never force-push or rewrite pushed history. Releases are tagged `vX.Y.Z`. Roll back with `git revert` or by redeploying a tag.

## Verification
- "Tests green" is not done. Show the Done-means check, run a negative control, and say what you did NOT verify.
- Back up "done" claims with `git status --short` and `git log --oneline origin/main..HEAD`.

## Always / Ask first / Never
- **Always:** run the check before committing; back up data before migrations.
- **Ask first:** new dependencies; changing storage keys, schemas, or seed data.
- **Never:** push to main; read `.env*`; commit secrets or login/session folders.

## References
- Process and lessons: https://github.com/colingjohnson-8/cgj-personal-sdlc (search `lessons/LESSONS.md` first)
- Rollback plan: `docs/REVERT.md`
