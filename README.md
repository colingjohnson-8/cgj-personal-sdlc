# cgj-personal-sdlc

My lightweight solo-developer SDLC for building with Claude Code: guardrails that are
**enforced** (hooks, permissions, branch protection), plus routines that make every change
**verifiable** and **reversible**.

Why: an earlier project built in the Claude web UI had no version history, no checks, and no
way back when things broke. Everything here exists so that can't happen again.

## What's here

| Path | What it is |
|---|---|
| `CLAUDE.md` | Standing brief Claude Code reads in this repo |
| `.githooks/pre-push` | Blocks pushes to `main`, force-pushes, and badly named branches |
| `.claude/settings.json` + `.claude/hooks/` | Permission rules and a PreToolUse hook that blocks destructive commands (Bash **and PowerShell**) |
| `scripts/new-project.ps1` | One command creates a new GitHub repo with all of this in place, see below |
| `project-template/` | Files every new project gets (CLAUDE.md with a Data & state section, .gitignore, REVERT.md) |
| `setup/ruleset-protect-main.json` | GitHub ruleset: PR required, no force-push or deletion, squash only |
| `scripts/worktree.sh`, `scripts/cleanup-merged-branches.sh` | Safe worktree and branch cleanup (squash-merge aware) |
| `templates/` | Kickoff header, REVERT plan, retrospective, decision log |
| `.github/pull_request_template.md` | PR checklist: evidence, negative control, rollback |
| `lessons/LESSONS.md` | The one home for durable lessons |
| `playbook/` | The full Agentic SDLC Playbook (chapters 00–11), unmodified reference copy |
| `setup/laptop.md` | How this Windows laptop is set up, to rebuild it from scratch |
| `user-claude/settings.json` | Versioned copy of my user-level `~/.claude/settings.json` |

## Every-task routine

1. Write the kickoff header. *Done means* is a check that could fail.
2. `git fetch origin --prune` then `git switch -c <type>/<topic> origin/main`
3. Plan mode (Shift+Tab): ask for assumptions, then approve a plan
4. Build. Use small commits, staged by name.
5. Run the check **and a negative control**
6. Verify Claude's "done" with `git status --short` and `git log --oneline origin/main..HEAD`
7. `git push -u origin HEAD` then `gh pr create`, pasting the check output
8. Review the diff (me plus a fresh Claude session), then `gh pr merge --squash --delete-branch`
9. Tag releases (`git tag -a vX.Y.Z`), deploy only from `main`, and verify live
10. Clean up and log one lesson in `lessons/LESSONS.md`

**Roll back:** for the fast path, redeploy the last good tag. For the clean path, `git revert <sha>` on a branch, then open a PR. Never use `reset` or force-push on `main`.

## Start a new project

```powershell
.\scripts\new-project.ps1 -Name my-project [-Private] [-Description "..."]
```

This creates the repo (refusing if it already exists or the target is on Google Drive), copies the guardrails
and template onto `chore/initial-import`, wires up the hooks, runs the guard self-test, and adds the
`protect-main` ruleset. Private repos need GitHub Pro for the ruleset; until then the local hook still guards `main`.
It doesn't push: fill in CLAUDE.md, then push and open the first PR.

## Set up a fresh clone

```bash
git config core.hooksPath .githooks
git config playbook.branchPattern '^(feat|fix|docs|chore|refactor|test|spike)/[a-z0-9._-]+$'
python .claude/hooks/block-destructive.py --self-test
```

## Credits

The pre-push hook, worktree/cleanup scripts, guard hooks, and templates are adapted from the
*Agentic SDLC Playbook*. Its author shared it with me and allows it to be posted publicly. The full,
unmodified playbook is in [`playbook/`](playbook/README.md); start with
[core principles](playbook/00-core-principles.md). Local changes to the copies at the repo root:
- PowerShell support in the guard hook;
- `type/topic` branch names for solo work;
- a slimmer PR template.
