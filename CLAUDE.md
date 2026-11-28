# cgj-personal-sdlc: CLAUDE.md

Personal SDLC repo: guardrail hooks, scripts, templates, project template, and the lessons log.
Windows laptop, PowerShell + Git Bash. Use `python`, not `python3`.

## Commands
- Check: `python .claude/hooks/block-destructive.py --self-test` (must print N/N passed)
- Hook wiring: `git config core.hooksPath` must print `.githooks`. If it prints nothing, stop and say so.

## Before any non-trivial task
1. Restate it as a kickoff header (`templates/kickoff-header.md`): Target / Done means / Constraints / Verification. *Done means* is a check that could fail.
2. List assumptions. Use plan mode; don't edit until the plan is approved.

## Source control
- Never commit to `main`. Branch `type/topic` (feat, fix, docs, chore, refactor, test, spike) from a freshly fetched `origin/main`.
- Stage explicit paths (no `git add -A`). Run `git rev-parse --abbrev-ref HEAD` before each commit.
- Conventional Commits: `type(scope): summary`. Each commit leaves the check passing.
- PR to `main` via `gh pr create`, paste the check output as evidence, then `gh pr merge --squash --delete-branch`.
- Never force-push or rewrite pushed history. To pick up a newer main, merge `origin/main` in.
- Worktrees only for parallel sessions (`claude --worktree <name>`).

## Verification
- "Tests green" is not done. Show the Done-means check passing, and say what you did NOT verify.
- For any new guard or test, run a negative control: prove it fails or blocks on bad input.
- Back up "done" claims with `git status --short` and `git log --oneline origin/main..HEAD`.

## Always / Ask first / Never
- **Always:** run the check before committing; add a self-test case for every new hook pattern.
- **Ask first:** new dependencies; changes to `user-claude/` or anyone's `~/.claude/settings.json`.
- **Never:** push to main; read `.env*`; put personal data (grades, schedules, emails) in this public repo.

## Where things live
- Lessons (search before repeating a known trap): `lessons/LESSONS.md`
- Templates: `templates/`. Laptop setup record: `setup/laptop.md`.
