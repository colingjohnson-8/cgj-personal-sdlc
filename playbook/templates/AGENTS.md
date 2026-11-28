# AGENTS.md: agent instructions for <repo name>

<!--
Starter instructions file for AI coding agents. Many tools read a file like this from the repo
root. Rename or symlink it to what your tool expects (AGENTS.md, CLAUDE.md, .cursorrules,
.github/copilot-instructions.md, ...). Keep it short: link to the playbook for the "why".
Everything here is COOPERATIVE (see playbook ch. 09). Enforce the critical items with hooks too.
-->

## Project

- **What this is:** <one paragraph>
- **Stack:** <languages, frameworks, package manager>
- **Check command:** `<e.g. npm run check>` (lint + types + tests). Run it before every commit.

## Before starting any non-trivial task

1. Restate the task as a kickoff header: Target / Done means / Constraints / Verification.
   *Done means* must be a check that would fail if the effect were absent.
2. List your assumptions and wait for confirmation if any would change the approach.
3. If the task rests on an integration you haven't proven, spike it first.

## Source control

- Work in **your own worktree** on **your own branch**: `<owner>/<type>/<topic>`, created from a freshly fetched `origin/main`. Never commit to `main`.
- Worktrees are **siblings** of the repo directory, never nested inside it.
- Stage **explicit paths** only. Run `git rev-parse --abbrev-ref HEAD` before every commit.
- Commit or stash before handing control back.
- Conventional Commits: `type(scope): summary`.
- In a fresh clone, run `<setup command, e.g. git config core.hooksPath .githooks>` first. If `git config core.hooksPath` prints nothing, the pre-push guardrail is off: stop and say so.
- Never force-push. Never rewrite pushed history: to pick up a newer `main`, merge `origin/main` into your branch. Rebase only before the first push. PRs are squash-merged.
- After merge, remove your worktree and delete your branch. Squash-merged branches look unmerged to `git branch --merged`; prove merge by PR state before using `-D`.

## Verification

- "Deploy succeeded" and "tests green" are not done. Show the *Done means* check passing, and say what you did **not** verify.
- Run a negative control for any new check.
- Every UI control needs a test proving its effect. Failures must show their real error.

## Always / Ask first / Never

- **Always:** <run the check command; stay within the assigned paths>
- **Ask first:** <adding dependencies; changing public interfaces; anything touching a shared environment>
- **Never:** <push to main; read secret files; delete outside the scratch dir `<path>`>

## Where things live

- Scratch files: `<path, e.g. /tmp/<agent>-scratch/>`
- Decision log / deferral ledger: `<paths>`
- Durable lessons (search before writing known-trap code): `<link>`
