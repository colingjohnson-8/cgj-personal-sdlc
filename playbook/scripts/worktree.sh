#!/usr/bin/env bash
# worktree.sh — create, check, and retire sibling git worktrees safely (playbook ch. 03, 04).
#
# Commands:
#   worktree.sh new <branch> [--base main] [--remote origin] [--dir <path>]
#       Fetches <remote>, pins BASE = <remote>/<base> SHA, creates <branch> at BASE in a SIBLING
#       directory of the primary clone (default: ../<repo>-<last branch segment>), refuses nested
#       or already-existing paths and existing branches, records BASE in
#       `git config branch.<branch>.playbookBase`, and prints the path and SHA.
#
#   worktree.sh check [--base main] [--remote origin]
#       Run inside a worktree. Verifies the pinned BASE is an ancestor of HEAD (exit 1 if not)
#       and reports how many commits <remote>/<base> has moved since (merge it in before the PR if > 0).
#
#   worktree.sh done <branch> [--base main] [--remote origin] [--pr-provider gh|glab|none]
#                             [--keep-remote] [--discard-ignored]
#       Run from the primary clone (or any other worktree). Refuses:
#         - the base branch and protected branches (git config playbook.protectedBranches,
#           default "main master"; entries may be shell globs such as 'release/*');
#         - unless the branch is PROVEN merged: A. ancestor of <remote>/<base>, or B. its PR/MR
#           is MERGED and the PR head equals the branch tip;
#         - if the worktree has uncommitted or untracked files, or IGNORED files (.env, local
#           config, build output) that `worktree remove` would silently delete. Pass
#           --discard-ignored once you've checked they are disposable.
#       Then: worktree remove → prune → fast-forward the primary clone's <base> → delete the
#       local branch only if its tip is still the proven SHA (atomic `update-ref -d <ref> <sha>`)
#       → delete the remote branch only if a MERGED PR's head equals the remote tip, with a
#       lease so a concurrent push is never lost. Without a PR provider the remote is kept.
#
# Exit codes: 0 = success · 1 = refused (safety check failed) · 2 = usage / environment error
#
# Requirements: bash 3.2+, git 2.17+. Optional: gh or glab (+ jq) for squash-merge proof.

set -euo pipefail

die()    { echo "error: $*" >&2; exit 2; }
refuse() { echo "refused: $*" >&2; exit 1; }
usage()  { sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'; }

abspath() { (cd "$1" 2>/dev/null && pwd -P); }

main_root() { git worktree list --porcelain | awk '/^worktree /{print substr($0,10); exit}'; }

wt_for_branch() {
  git worktree list --porcelain |
    awk -v b="branch refs/heads/$1" '/^worktree /{p=substr($0,10)} $0==b {print p}'
}

all_worktrees() { git worktree list --porcelain | awk '/^worktree /{print substr($0,10)}'; }

# is_protected <branch>: the base, or any entry of playbook.protectedBranches (same key as pre-push).
is_protected() {
  local p
  [ "$1" = "$BASE" ] && return 0
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    # shellcheck disable=SC2254
    case "$1" in $p) return 0 ;; esac
  done <<EOF
$({ git config --get playbook.protectedBranches 2>/dev/null || echo 'main master'; } | tr ' ' '\n')
EOF
  return 1
}

pick_provider() {
  if [ -z "$PROVIDER" ]; then
    if command -v gh >/dev/null 2>&1; then PROVIDER=gh; else PROVIDER=none; fi
  fi
  case "$PROVIDER" in
    gh)   command -v gh >/dev/null 2>&1 || die "'gh' is not installed" ;;
    glab) if ! command -v glab >/dev/null 2>&1 || ! command -v jq >/dev/null 2>&1; then
            die "--pr-provider glab needs 'glab' and 'jq'"
          fi ;;
    none) ;;
    *)    die "--pr-provider must be gh, glab, or none" ;;
  esac
}

# Prints the head SHA of the branch's MERGED PR/MR, or nothing.
pr_head() {
  local out state sha
  case "$PROVIDER" in
    gh)
      out="$(gh pr view "$1" --json state,headRefOid --jq '.state + " " + .headRefOid' 2>/dev/null || true)"
      state="${out%% *}"; sha="${out#* }"
      [ "$state" = MERGED ] && printf '%s\n' "$sha" ;;
    glab)
      out="$(glab mr view "$1" --output json 2>/dev/null || true)"
      [ -n "$out" ] || return 0
      state="$(printf '%s' "$out" | jq -r '.state // empty')"
      sha="$(printf '%s' "$out" | jq -r '.sha // empty')"
      [ "$state" = merged ] && printf '%s\n' "$sha" ;;
    none) ;;
  esac
  return 0
}

[ $# -ge 1 ] || { usage; exit 2; }
CMD="$1"; shift
case "$CMD" in -h|--help|help) usage; exit 0 ;; esac

BRANCH=''
BASE=main
REMOTE=origin
DIR=''
PROVIDER=''
KEEP_REMOTE=0
DISCARD_IGNORED=0

if [ "$CMD" = new ] || [ "$CMD" = "done" ]; then
  [ $# -ge 1 ] && [ "${1#-}" = "$1" ] || die "usage: worktree.sh $CMD <branch> [options]"
  BRANCH="$1"; shift
fi
while [ $# -gt 0 ]; do
  case "$1" in
    --base|--remote|--dir|--pr-provider)
      [ $# -ge 2 ] && [ -n "$2" ] && [ "${2#-}" = "$2" ] || die "$1 needs a value"
      case "$1" in
        --base)        BASE="$2" ;;
        --remote)      REMOTE="$2" ;;
        --dir)         DIR="$2" ;;
        --pr-provider) PROVIDER="$2" ;;
      esac
      shift 2 ;;
    --keep-remote)     KEEP_REMOTE=1; shift ;;
    --discard-ignored) DISCARD_IGNORED=1; shift ;;
    -h|--help)         usage; exit 0 ;;
    *)                 die "unknown option: $1" ;;
  esac
done
BASE_REF="refs/remotes/$REMOTE/$BASE"

git rev-parse --git-dir >/dev/null 2>&1 || die "not inside a git repository"
if [ -n "$BRANCH" ]; then
  git check-ref-format --branch "$BRANCH" >/dev/null 2>&1 || die "invalid branch name: $BRANCH"
fi

fetch() { git fetch --prune --quiet "$REMOTE" || die "git fetch --prune $REMOTE failed"; }
base_sha() { git rev-parse --verify --quiet "$BASE_REF^{commit}" || die "$REMOTE/$BASE not found"; }

cmd_new() {
  local root parent target base wt wta
  root="$(main_root)"
  if git show-ref --verify --quiet "refs/heads/$BRANCH"; then
    refuse "branch '$BRANCH' already exists locally (pick a new name, or 'cd' to its worktree)"
  fi
  [ -n "$DIR" ] || DIR="$(dirname "$root")/$(basename "$root")-${BRANCH##*/}"
  [ ! -e "$DIR" ] || refuse "'$DIR' already exists (another writer's worktree?). Use --dir."
  parent="$(abspath "$(dirname "$DIR")")" || refuse "parent directory of '$DIR' does not exist"
  target="$parent/$(basename "$DIR")"

  # Nesting guard: the new worktree must not live inside ANY existing worktree, including the primary.
  while IFS= read -r wt; do
    [ -n "$wt" ] || continue
    wta="$(abspath "$wt")" || continue
    case "$target/" in "$wta"/*) refuse "'$target' is inside the worktree '$wta'. Worktrees must be siblings, never nested." ;; esac
  done <<EOF
$(all_worktrees)
EOF

  fetch
  base="$(base_sha)"
  git worktree add --quiet --no-track -b "$BRANCH" "$target" "$base"
  git config "branch.$BRANCH.playbookBase" "$base"

  echo "worktree: $target"
  echo "branch:   $BRANCH"
  echo "base:     $REMOTE/$BASE @ $base   (pinned; verify later with: worktree.sh check)"
  echo
  echo "next:     cd \"$target\""
}

cmd_check() {
  local branch pinned behind
  branch="$(git symbolic-ref --quiet --short HEAD)" || refuse "detached HEAD; run inside a branch worktree"
  pinned="$(git config --get "branch.$branch.playbookBase" || true)"
  [ -n "$pinned" ] || refuse "no pinned base recorded for '$branch' (created without worktree.sh new?)"
  fetch
  if ! git merge-base --is-ancestor "$pinned" HEAD; then
    refuse "pinned base $pinned is NOT an ancestor of HEAD. This branch is not built on the base you think it is."
  fi
  behind="$(git rev-list --count "HEAD..$BASE_REF")"
  echo "ok: '$branch' is built on pinned base $pinned"
  if [ "$behind" -gt 0 ]; then
    echo "note: $REMOTE/$BASE has $behind commit(s) not in HEAD. Merge $REMOTE/$BASE into the branch (rebase only if it was never pushed) and re-run checks before the PR."
  else
    echo "ok: up to date with $REMOTE/$BASE"
  fi
}

cmd_done() {
  local wt wta here root tip proof head rtip ignored
  pick_provider
  if is_protected "$BRANCH"; then
    refuse "'$BRANCH' is the base or a protected branch. 'done' only retires feature branches."
  fi
  git show-ref --verify --quiet "refs/heads/$BRANCH" || refuse "no local branch '$BRANCH'"
  wt="$(wt_for_branch "$BRANCH")"
  here="$(abspath "$(git rev-parse --show-toplevel)")"
  if [ -n "$wt" ]; then
    wta="$(abspath "$wt")"
    [ "$wta" != "$here" ] || refuse "you are inside the worktree being removed. Run this from the primary clone: cd \"$(main_root)\""
    [ "$wta" != "$(abspath "$(main_root)")" ] || refuse "'$BRANCH' is checked out in the primary clone. Switch it to $BASE first."
    if [ -n "$(git -C "$wt" status --porcelain --untracked-files=all)" ]; then
      refuse "worktree '$wt' has uncommitted or untracked changes. Commit, move, or discard them first."
    fi
    ignored="$(git -C "$wt" status --porcelain --untracked-files=all --ignored | grep -c '^!! ' || true)"
    if [ "$ignored" -gt 0 ] && [ "$DISCARD_IGNORED" -eq 0 ]; then
      refuse "worktree '$wt' has $ignored ignored file(s) or dir(s) (.env? local config? build output?) that 'worktree remove' would delete. List them with: git -C \"$wt\" status --ignored. Move what you need, then re-run with --discard-ignored."
    fi
  fi

  fetch
  tip="$(git rev-parse "refs/heads/$BRANCH")"
  head="$(pr_head "$BRANCH")"
  if git merge-base --is-ancestor "$tip" "$BASE_REF"; then
    proof=ancestor
  elif [ -z "$head" ] && [ "$PROVIDER" = none ]; then
    refuse "'$BRANCH' is not an ancestor of $REMOTE/$BASE and no PR provider is available to prove a squash merge. Keeping it."
  elif [ -z "$head" ]; then
    refuse "'$BRANCH' is not proven merged (not an ancestor of $REMOTE/$BASE; no merged PR). Keeping it."
  elif [ "$head" != "$tip" ]; then
    refuse "the PR merged at $head, but '$BRANCH' is now at $tip (commits after the merge). Keeping it."
  else
    proof=pr-merged
  fi
  echo "merged: '$BRANCH' at $tip ($proof)"

  if [ -n "$wt" ]; then
    git worktree remove "$wt"
    echo "removed worktree: $wt"
  fi
  git worktree prune

  root="$(main_root)"
  if [ "$(git -C "$root" symbolic-ref --quiet --short HEAD || true)" = "$BASE" ]; then
    if git -C "$root" merge --ff-only --quiet "$BASE_REF" 2>/dev/null; then
      echo "primary clone: $BASE fast-forwarded to $REMOTE/$BASE"
    else
      echo "warning: could not fast-forward $BASE in $root; update it by hand (git pull --ff-only)" >&2
    fi
  fi

  # Delete only if the branch still points at the proven SHA. `update-ref -d <ref> <old>` is
  # atomic, so a commit that lands between the proof and now keeps the branch (no -D race).
  if ! git update-ref -d "refs/heads/$BRANCH" "$tip" 2>/dev/null; then
    refuse "'$BRANCH' moved since it was proven merged at $tip. Kept; the worktree is already removed."
  fi
  git config --remove-section "branch.$BRANCH" 2>/dev/null || true
  echo "deleted branch: $BRANCH (was $tip)"

  if [ "$KEEP_REMOTE" -eq 0 ]; then
    rtip="$(git rev-parse --verify --quiet "refs/remotes/$REMOTE/$BRANCH" || true)"
    if [ -z "$rtip" ]; then
      echo "remote branch: already gone (auto-deleted by the host, or never pushed)"
    elif [ -z "$head" ]; then
      # Ancestry is not enough: a freshly pushed, still-empty branch is an ancestor too.
      echo "remote branch: kept. No merged PR proves what was merged; delete $REMOTE/$BRANCH by hand once you're sure."
    elif [ "$rtip" != "$head" ]; then
      echo "warning: $REMOTE/$BRANCH is at $rtip, not the merged PR head $head; left in place" >&2
    elif git push --quiet --force-with-lease="refs/heads/$BRANCH:$rtip" "$REMOTE" ":refs/heads/$BRANCH"; then
      echo "deleted remote branch: $REMOTE/$BRANCH (was $rtip)"
    else
      echo "warning: $REMOTE/$BRANCH moved since the fetch (lease failed); left in place" >&2
    fi
  fi

  echo
  git worktree list
}

case "$CMD" in
  new)   cmd_new ;;
  check) cmd_check ;;
  done)  cmd_done ;;
  *)     die "unknown command: $CMD (new | check | done)" ;;
esac
