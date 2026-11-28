# Scripts

Three plain-git helpers that implement the playbook's branching, worktree, and cleanup rules. They need only `bash` (3.2+) and `git`. `gh` or `glab` are optional and let the scripts prove squash merges. `jq` is optional too, for the ownership map and `glab`. Each script prints its full help with `--help`.

| Script | What it does | Chapter |
|---|---|---|
| [`worktree.sh`](worktree.sh) | `new` creates a sibling worktree at a pinned, freshly fetched base. `check` verifies the base. `done` retires a merged worktree and branch. | [03](../03-worktrees-and-isolation.md), [04](../04-merge-and-cleanup.md) |
| [`cleanup-merged-branches.sh`](cleanup-merged-branches.sh) | Squash-merge-safe sweep of merged branches. Dry-run by default. | [04](../04-merge-and-cleanup.md) |
| [`pre-push`](pre-push) | Git hook. Blocks pushes to protected branches, force-pushes, badly named branches, and frozen-zone edits. | [02](../02-branching-and-commits.md), [05](../05-parallel-and-multi-agent-work.md), [09](../09-guardrails-and-agent-config.md) |

All three refuse rather than guess. When they can't prove something is safe (a merge, a base, a fast-forward), they stop and say why.

## `worktree.sh`

```bash
# Start work: fetch, pin origin/main, create ../myrepo-bulk-export on a new branch
scripts/worktree.sh new alex/feat/bulk-export
cd ../myrepo-bulk-export

# Before opening the PR: is my branch built on the pinned base? Has main moved since?
scripts/worktree.sh check

# After the PR merges (run from the primary clone):
scripts/worktree.sh done alex/feat/bulk-export
```

`new` refuses in these cases:

- the branch already exists;
- the target directory exists, which usually means another writer is using it;
- the target is **inside** any existing worktree (nesting guard).

It always branches from `origin/<base>` after a fetch, never from a possibly stale local `main`. It records the base SHA in `git config branch.<branch>.playbookBase`.

`done` refuses in these cases:

- the branch is the base or a protected branch (`playbook.protectedBranches`, the same key `pre-push` uses);
- you're inside the worktree being removed;
- the worktree has uncommitted or untracked files;
- the worktree has **ignored** files, such as `.env`, local config, or build output. `git worktree remove` deletes these without asking. Check them, then re-run with `--discard-ignored`;
- the branch isn't **proven** merged.

A branch counts as proven merged in two cases:

- **A:** it's an ancestor of `origin/<base>`.
- **B:** its PR or MR is MERGED and the PR head equals the branch tip.

The local branch is deleted with `git update-ref -d <ref> <proven-sha>`, which is atomic. A commit that lands after the proof keeps the branch.

The remote branch is deleted only when a MERGED PR's head equals the remote tip, and the push uses `--force-with-lease`, so a concurrent push is never lost. Ancestry alone isn't enough, because a freshly pushed empty branch is an ancestor too. With `--pr-provider none` the remote branch is kept.

## `cleanup-merged-branches.sh`

```bash
scripts/cleanup-merged-branches.sh                          # dry run, local branches
scripts/cleanup-merged-branches.sh --prefix 'alex/*'        # only my branches
scripts/cleanup-merged-branches.sh --scope all --apply      # local + remote, with a confirmation prompt
scripts/cleanup-merged-branches.sh --pr-provider none       # no host CLI: squash merges reported, never deleted
scripts/cleanup-merged-branches.sh --protect 'release/*'    # never touch these (base + playbook.protectedBranches always are)
```

| Flag | Default | Notes |
|---|---|---|
| `--scope local\|remote\|all` | `local` | **Remote** deletes require proof B (a merged PR). Ancestry alone isn't enough, because a freshly pushed branch with no commits is also an "ancestor." |
| `--base <branch>` | `main` | |
| `--remote <name>` | `origin` | |
| `--prefix <glob>` | `*` | Shell glob over branch names. |
| `--pr-provider gh\|glab\|none` | `gh` if installed, else `none` | |
| `--apply` / `--yes` | off | `--yes` skips the prompt. It's required when stdin isn't a terminal. |
| `--no-fetch` | off | |

These branches are never touched: the base branch, the current branch, and any branch checked out in a worktree. If a local delete fails, the matching remote delete is skipped too.

## `pre-push`

Add it to the repo once and commit it:

```bash
mkdir -p .githooks
cp scripts/pre-push .githooks/pre-push && chmod +x .githooks/pre-push
git add .githooks/pre-push && git commit -m "chore: add pre-push guardrail hook"
```

Then wire it up **in every clone**. `core.hooksPath` is stored in the clone's local `.git/config`, so worktrees of that clone share it, but a fresh clone (a teammate's, a CI runner's, a cloud agent's) has no hook until it runs:

```bash
git config core.hooksPath .githooks    # put this in your setup / bootstrap step
```

`git config core.hooksPath` printing nothing means the hook isn't active in this clone. The `playbook.*` keys below are clone-local too; set them in the same bootstrap step.

Configure it with `git config`:

| Key | Default |
|---|---|
| `playbook.protectedBranches` | `main master` |
| `playbook.branchPattern` | `^[a-z0-9._-]+/(feat\|fix\|docs\|chore\|refactor\|test\|spike)/[a-z0-9._-]+$` (that is, `<owner>/<type>/<topic>`) |
| `playbook.ownershipMap` | unset. Points to a JSON file shaped like [`ownership-map.example.json`](../templates/ownership-map.example.json); the env var `OWNERSHIP_MAP` overrides it. |
| `playbook.baseBranch` | unset. The branch the frozen check diffs against; falls back to the first protected branch that exists on the remote. |

When an ownership map is set, a push that changes a path matching any `.zones.frozen` glob is blocked. The integrator can override deliberately with `PLAYBOOK_ALLOW_FROZEN=1 git push …`.

"Changes" means the branch's whole diff against its merge-base with the remote base branch. A frozen edit made inside a merge commit counts, and so does moving a file out of the frozen zone (renames count as a delete plus an add). Changes that came in by merging the base branch don't count. A branch that touches a frozen path is flagged on every push until it merges or reverts the change.

**Client-side hooks can be skipped** (`git push --no-verify`). Always pair this hook with server-side branch protection ([ch. 09 §5](../09-guardrails-and-agent-config.md)).

## Test them before you trust them

Each gate was tested against known-bad input, following [ch. 06 §4](../06-definition-of-done.md). Repeat that when you adapt one:

- **`pre-push`:** a push to `main`, a force-push after `--amend`, a branch named `Bad_Name`, a frozen-path edit, a rename out of the frozen zone, and a frozen edit inside a merge commit must all be **blocked**. After you merge a base branch that changed a frozen file, the push must be **allowed**. A push of `me/feat/x` must be **allowed**.
- **`cleanup-merged-branches.sh`:** set up one branch merged with a merge commit, one squash-merged, and one unmerged. With `--pr-provider none --apply`, only the first may be deleted. Protected and `--protect` branches must survive even when merged. A remote branch pushed to after the scan (use `--no-fetch` to simulate) must survive the delete.
- **`worktree.sh`:** these must all be refused: `new` into a nested path; `done` on the base, a protected branch, an unmerged branch, a worktree with ignored files, and a squash-merged branch without a PR provider. The remote branch must be kept unless the PR head equals its tip.

Run `shellcheck` on any edit.
