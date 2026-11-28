# 04 — Merge & Cleanup

Merged branches and abandoned worktrees pile up quickly when agents create a dozen a day. Cleanup is part of the task, not a quarterly chore. It's also where the most convincing git lie lives.

## 1. Clean up as the last step of the task that merged it

**Rule:** the moment a PR merges, the writer that owned it removes its worktree and deletes its branch, locally and on the remote.

```bash
cd ~/code/myrepo                                # primary clone
git worktree remove ../myrepo-bulk-export
git worktree prune
git fetch --prune origin
git pull --ff-only                              # update primary main BEFORE deleting
gh pr view alex/feat/bulk-export --json state,headRefOid     # → MERGED + a SHA
git rev-parse alex/feat/bulk-export             # must equal headRefOid
git branch -d alex/feat/bulk-export             # refuses after a squash merge → -D (see below)
git push origin --delete alex/feat/bulk-export  # skip if the host auto-deleted it
```

**Expect `-d` to refuse after a squash merge.** `git branch -d` checks the branch against its upstream if that ref still exists, otherwise against `HEAD`. Once `fetch --prune` removes the deleted remote branch, it compares against `main`, and a squash-merged branch is never an ancestor of `main` (§2). Switch to `-D` only because the two lines above proved MERGED at the branch tip, never just because `-d` complained. (The reverse trap: a `-d` that *succeeds* before the prune proves nothing, because a branch is always "merged" into its own unchanged upstream.)

[`scripts/worktree.sh done <branch>`](scripts/worktree.sh) wraps this with the safety checks below. Instead of `-d`/`-D`, it deletes the local branch with `git update-ref -d` against the proven tip, so a commit that lands after the proof keeps the branch.

## 2. The squash-merge trap

When a PR is **squash-merged**, its commits are replaced on `main` by a single new commit with a new SHA. The branch's original commits are never ancestors of `main`. So:

| Command | What it reports for a squash-merged branch |
|---|---|
| `git branch --merged main` | **Not listed.** Looks unmerged. |
| `git cherry main <branch>` | `+` for every commit. Looks unmerged. |
| `git log main..<branch>` | Shows every commit. Looks unmerged. |
| `git branch -d <branch>` | **Refuses:** "not fully merged." |

All four say the shipped work is unmerged. Agents and people react in one of two wrong ways: they leave the branch forever, or they try to "re-merge" work that already shipped.

**A branch is merged if either proof holds:**

- **A. Ancestry:** `git merge-base --is-ancestor <branch> origin/main` exits 0 (true for merge commits and fast-forwards).
- **B. PR state:** the hosting service reports the PR as **MERGED**, e.g. `gh pr view <branch> --json state,headRefOid` or `glab mr view <branch>`, **and** the PR's head commit equals the branch's current tip. This is the only reliable proof for squash and rebase merges. The head check matters: if someone committed to the branch after the merge, MERGED is true but those commits were never merged.

**Deletion rules:**

- Use `git branch -d` (safe delete) by default.
- Use `git branch -D` (force) **only** after proof B confirms MERGED at the branch tip. Never on a hunch, never because `-d` complained.
- If neither proof is available (no CLI for your host, no network), **keep the branch** and report it as "not proven merged." Don't guess.
- **Never delete another writer's branch.** The `<owner>/` prefix in the branch name ([ch. 02](02-branching-and-commits.md)) is what makes "mine" checkable.

## 3. Sweeping a backlog

For accumulated branches, use [`scripts/cleanup-merged-branches.sh`](scripts/cleanup-merged-branches.sh):

- **Dry-run by default.** It reports what it *would* delete and why (ancestor vs PR-state). Add `--apply` to act.
- `--prefix 'alex/*'` limits it to your branches.
- `--pr-provider gh|glab|none`. With `none`, squash-merged branches can't be proven, so they're kept and reported as "not proven merged."
- Local deletes follow §2 exactly: `-d` for ancestry-proven branches, `-D` only when proof B holds (PR MERGED **and** PR head = branch tip). A branch with commits after its merged PR is kept.
- **Remote** deletes require proof B. Ancestry alone isn't enough there: a freshly pushed branch with no new commits is also an ancestor of `main`.
- It never touches the base branch, the current branch, or a branch checked out in any worktree. If a local delete fails, the matching remote delete is skipped.

## 4. Integration order when several PRs land together

When parallel tracks finish at once ([ch. 05](05-parallel-and-multi-agent-work.md)):

1. **Merge in dependency order.** Each PR's `Depends on:` line defines the DAG. Merge foundations (schemas, interfaces, shared libraries) before consumers.
2. **Re-verify after each merge.** Merge the new `origin/main` into the next PR's branch (don't rebase a pushed branch; [ch. 02](02-branching-and-commits.md)), re-run its checks, then merge. A green PR against an old main proves nothing about the new one.
3. **Use a short-lived integration branch** only when PRs must be tested *together* before any land. Merge it promptly; don't let it become a second `main`.
4. **Roll back in reverse order.** If merge 3 of 5 breaks things, revert 3, then (if needed) 2 and 1. Don't revert out of order.
5. **Tag before the batch** (`pre-<batch>-YYYY-MM-DD`) so there's a one-line rollback target.

## 5. Worktree hygiene

- `git worktree list` should show only the primary clone plus *active* work. Anything else is a leak.
- `git worktree prune` removes records of worktrees whose directories are gone.
- Removing a worktree with uncommitted changes needs `--force`. Look at what's in it before you force anything; it might be another writer's in-flight work.

---

## Why

> **The branches that looked unshipped.** After a multi-PR build, every feature branch was squash-merged. A later cleanup pass ran `git branch --merged main`, got an empty list, and concluded nothing had merged. It nearly opened "re-merge" PRs for shipped work. The PR states all said MERGED. The sweep script now checks ancestry *or* PR state, and treats "can't prove it" as "keep it."

## Checklist

- [ ] Worktree removed and pruned after merge.
- [ ] Merge proven by ancestry **or** PR state before deleting.
- [ ] `-d` used; `-D` only after PR state MERGED at the branch tip.
- [ ] Remote branch deleted (or confirmed auto-deleted).
- [ ] Primary clone `main` fast-forwarded.
- [ ] `git worktree list` and `git branch -a` show no leftovers of this task.
- [ ] Batch merges done in dependency order, re-verified after each.
