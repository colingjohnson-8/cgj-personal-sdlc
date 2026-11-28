# 02 — Branching & Commits

How work moves from a writer's head to `main`. The goal is that no writer can damage another's work, and nothing reaches `main` without review.

## 1. The only path to main

```mermaid
flowchart LR
    A[Fetch origin] --> B[Branch from origin/main<br/>in own worktree]
    B --> C[Work + commit<br/>explicit paths]
    C --> D[Validate locally<br/>lint · tests · checks]
    D --> E[Push branch]
    E --> F[Open PR]
    F --> G[Review<br/>human and/or fresh-context agent]
    G -->|changes requested| C
    G -->|approved| H[Human squash-merges]
    H --> I[Delete branch + worktree<br/>ch. 04]
```

- **Nobody pushes to `main` directly**, human or agent. Enforce it server-side (branch protection) *and* client-side (the [`pre-push`](scripts/pre-push) hook), because agents don't read banners.
- **A human makes the final merge.** Agents can open, update, and review PRs. The operator decides when work lands.
- **Squash-merge is the policy.** It keeps `main` one-commit-per-change and easy to revert. It has one sharp edge for cleanup; see [ch. 04](04-merge-and-cleanup.md).
- **Update a pushed branch by merging, not rebasing.** When `main` moves, run `git fetch origin && git merge origin/main` on your branch. The squash at the end flattens those merge commits, so they cost nothing. Rebase only before the branch's first push (§5).

## 2. Branch naming

Use `<owner>/<type>/<topic>`, for example `alex/feat/bulk-export`, `agent-ui/fix/date-filter`, `ci/chore/bump-deps`.

- `owner`: a person's handle or an agent's track name. This tells you at a glance whose branch it is and who may delete it.
- `type`: `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `spike`.
- `topic`: short kebab-case.

Pick one convention and enforce it with a regex in the pre-push hook.

- **The owner segment is mandatory whenever more than one writer works in the repo**, which includes any multi-agent run ([ch. 05](05-parallel-and-multi-agent-work.md)). It's what makes "never delete another writer's branch" ([ch. 04](04-merge-and-cleanup.md)) checkable, and what lets a cleanup sweep scope itself with `--prefix 'alex/*'`.
- A solo human on a single-writer repo may drop it (`feat/bulk-export`). Add it back before the first agent or teammate joins.

## 3. Always branch from a freshly fetched base

```bash
git fetch origin --prune
git worktree add -b alex/feat/bulk-export ../repo-bulk-export origin/main
```

Branch from **`origin/main`**, not local `main`. Local `main` is whatever it was the last time someone pulled, often days old. See [ch. 03](03-worktrees-and-isolation.md) for why this matters more with agents.

## 4. Commits

- **Conventional Commits:** `type(scope): summary`, with the scope set to the *domain* (`feat(export): add CSV streaming`), not the file.
- **One commit per logical unit.** Each commit does one thing and says what it is. Some teams go stricter (one commit per file) for traceability; pick a rule and keep it.
- **Stage explicit paths.** `git add path/to/file`, never `git add -A` or `git add .` in a tree another writer might share. A blanket add sweeps up whatever is lying around, including someone else's half-finished edit.
- **Verify the branch before every commit** when concurrency is possible:

  ```bash
  git rev-parse --abbrev-ref HEAD   # must print the branch you intend
  ```

  Don't trust the branch you saw at session start. Another writer may have switched it since.
- **Commit or stash before yielding.** Before you hand control back (end of a turn, spawning a sub-agent, a long wait), commit your edit to your branch or stash it with a unique label. Uncommitted edits in a shared tree get swept into other people's commits.
- **Attribute agent work.** If an agent wrote it, say so in the commit trailer (e.g. `Co-Authored-By:`). Reviewers calibrate differently when they know.

## 5. History rules

- **Never rewrite pushed history:** no force-push, no rebase of published commits. Rebase freely *before* the first push; after it, bring in `main` with a merge (§1). A rewritten branch strands anyone who fetched it, and it invalidates the commit a reviewer approved.
- **Tag before risky merges** (`git tag pre-<change>-YYYY-MM-DD`) so a rollback target exists without archaeology.
- **No secrets in commits, ever.** Keep tracked config with placeholders plus an untracked local override file (see [ch. 09](09-guardrails-and-agent-config.md)). If a secret lands in a commit, rotate it. Deleting the commit isn't enough.

## 6. Pull requests

Use [`templates/pull-request.md`](templates/pull-request.md). A good agent-era PR states:

- **What and why**, in two sentences.
- **Depends on / blocks / conflicts with** other open PRs, so the integrator can order merges.
- **Verification evidence**: the actual output of the *Done means* check, not "tests pass".
- **What was deferred** and where it's logged.

---

## Why

> **The commit that landed on someone else's branch.** Two agent sessions shared one working tree. One finished a docs change and committed, but the other session had checked out its feature branch in the meantime. The session-start status still said `main`, so the wrong-branch state was invisible. Recovery took a cherry-pick, a stash of the other session's files, and a branch restore. A one-line `git rev-parse --abbrev-ref HEAD` before the commit would have stopped it.

> **The sweep.** An agent ran `git add README.md` while another session had an uncommitted edit to the same file in the same tree. The second session's edit shipped under the first agent's PR. Nothing was lost, but the change landed in the wrong review, under the wrong description. Explicit staging doesn't help when the *file* is shared; commit-before-yield or a separate worktree does.

## Checklist

- [ ] Branch named `<owner>/<type>/<topic>` (or your team's convention).
- [ ] Branched from freshly fetched `origin/main`.
- [ ] Staged explicit paths; no blanket `add`.
- [ ] Ran `git rev-parse --abbrev-ref HEAD` before committing.
- [ ] Committed or stashed before handing off control.
- [ ] PR lists dependencies, verification evidence, and deferrals.
- [ ] Pushed branch updated by merging `origin/main`, never rebased or force-pushed; no secrets committed.
