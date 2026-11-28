# 03 — Worktrees & Isolation

A git worktree is a second (third, tenth) checkout of the same repository, each with its own working directory and checked-out branch, all sharing one object database. It's the cheapest way to give every writer a separate desk.

## 1. One writer per worktree

**Rule:** do file-modifying work in your own worktree, on your own branch. The primary clone stays on `main`, read-only, for pulling and orientation.

- **Isolate because concurrency is possible, not because the change is big.** "It's a tiny edit" is self-graded and erodes. Everyone thinks their change is small, so the rule dies on the change that needed it. "I'm the only one working right now" is also unverifiable: background agents, scheduled jobs, and teammates don't announce themselves.
- **Sub-agents that write always get their own worktree.** No exceptions for "only one of them writes" or "their files don't overlap." Most agent harnesses support this directly (e.g. an `isolation: worktree` option on the spawn call).

## 2. Siblings, never nested

Put worktrees **next to** the repo, not inside it:

```text
~/code/
├── myrepo/                 ← primary clone, stays on main
├── myrepo-bulk-export/     ← worktree: alex/feat/bulk-export
└── myrepo-date-filter/     ← worktree: agent-ui/fix/date-filter
```

A worktree nested inside the repo shows up as untracked files in the parent, gets picked up by blanket `add`s, confuses tools that walk the tree, and risks `.git` path confusion. Check before creating:

```bash
new_path=../myrepo-bulk-export                         # where the worktree will go
parent_dir=$(dirname "$new_path")                      # must already exist
top=$(cd "$(git rev-parse --show-toplevel)" && pwd -P) # -P resolves symlinks on both sides
dest="$(cd "$parent_dir" && pwd -P)/$(basename "$new_path")"
# Trailing slashes stop /code/myrepo-x matching /code/myrepo, and catch dest == top.
case "$dest/" in "$top"/*) echo "refusing: nested worktree"; exit 1;; esac
```

[`scripts/worktree.sh`](scripts/worktree.sh) does this for you.

## 3. Isolation ≠ a correct base

A worktree stops writers from **colliding**. It does nothing to stop a writer **building on stale code**. Those are different failures that need different guards.

```mermaid
flowchart TD
    F[git fetch origin --prune] --> P["BASE=$(git rev-parse origin/main)<br/>pin the base SHA"]
    P --> W["git worktree add -b branch ../repo-topic $BASE"]
    W --> B[Build]
    B --> V{"git merge-base --is-ancestor<br/>$BASE HEAD ?"}
    V -->|yes| R{origin/main moved<br/>since BASE?}
    V -->|no| X[STOP: wrong base]
    R -->|no| PR[Open PR]
    R -->|yes| RB[Merge origin/main in<br/>or rebase if never pushed<br/>re-run checks] --> PR
```

- **Pin the base SHA** at creation and record it (in the PR, the decision log, or the sub-agent's prompt).
- **Know what your tool branches from.** Some agent harnesses create worktrees from *local* `main`. If local `main` is behind, every sub-agent starts stale. Fetch and fast-forward the primary clone first, or create worktrees explicitly from `origin/main`.
- **Verify before integrating:** `git merge-base --is-ancestor $BASE HEAD` proves the branch contains the base you meant. `scripts/worktree.sh check` runs this against the base it pinned at creation and tells you how far `origin/main` has moved since.
- **Constrain paths, too.** Give each parallel writer a path allowlist ("you may edit `src/export/**` and `tests/export/**`"). Isolation doesn't stop a writer editing the wrong file in its own copy.

## 4. Distinct worktrees per writer

Give every concurrent writer a **distinct, named** worktree. Don't let a tool reuse one shared "agent slot" directory. Two agents sharing a slot will swap branches under each other.

Add a self-check at the start of each writer's session:

```bash
git rev-parse --show-toplevel     # is this MY worktree path?
git rev-parse --abbrev-ref HEAD   # is this MY branch?
```

## 5. Reviewers use a detached worktree

A reviewer shouldn't check out the author's branch in the author's worktree, or in the primary clone. Create a detached, read-only worktree at the exact SHA under review:

```bash
git worktree add --detach ../repo-review-1234 <sha>
```

Record the SHA you reviewed. If the branch moves after your review, the review is stale.

## 6. The one exception: live-linked configuration

Some files take effect the instant they're edited *in a specific path*: config directories symlinked into a tool's home, editor settings, shell dotfiles, agent skill or prompt files loaded from the primary clone. An edit made in a worktree is **invisible** to the running tool until it merges, so you'd silently test the old version.

For that narrow, **path-defined** case only:

- Work on a **feature branch in the primary clone** (never directly on `main`).
- Fetch and branch from `origin/main` first.
- Verify the branch before every commit.
- **Commit or stash before yielding.** In a shared tree, this is your only guard.

Keep the exception path-scoped ("files under `config/live/**`"), so any agent can check whether it applies. "My change is small" or "I'm alone" are self-assessments; don't build exceptions on them.

## 7. Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Created: fetch + worktree add from origin/main
    Created --> Working: commits on own branch
    Working --> Working: commit-before-yield
    Working --> InReview: push + PR
    InReview --> Working: changes requested
    InReview --> Merged: human squash-merges
    Merged --> Removed: worktree remove + prune
    Removed --> [*]: branch deleted (ch. 04)
```

---

## Why

> **Three of four agents on stale main.** A fan-out build spawned four sub-agents in isolated worktrees. The harness branched each worktree from the primary clone's *local* `main`, which was several merges behind `origin/main`. Three of the four built against code that no longer existed on the remote. Isolation worked perfectly; the base was wrong. The fix: fetch and fast-forward local main (or branch from `origin/main` explicitly) before every fan-out, and verify with `merge-base --is-ancestor` at integration.

> **The shared slot.** A tool placed every spawned agent's worktree in the same nested directory. Two agents ran concurrently, each checking out its own branch in that directory, and each kept finding the other's files. Distinct, sibling, named worktrees per agent fixed it.

## Checklist

- [ ] My work is in my own worktree, on my own branch.
- [ ] Worktree is a sibling of the repo, not nested inside it.
- [ ] Created from freshly fetched `origin/main`; base SHA recorded.
- [ ] Parallel writers each have a distinct worktree and a path allowlist.
- [ ] `git merge-base --is-ancestor $BASE HEAD` passes before integration.
- [ ] Reviews done in a detached worktree at a recorded SHA.
- [ ] Live-linked config edits (only) on a feature branch in the primary clone, with commit-before-yield.
