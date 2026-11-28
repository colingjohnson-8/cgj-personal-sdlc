#!/usr/bin/env bash
# cleanup-merged-branches.sh — squash-merge-safe sweep of merged git branches.
#
# Dry-run by default: reports what it WOULD delete and why. Add --apply to act.
# See playbook ch. 04 for the reasoning ("the squash-merge trap").
#
# A branch counts as merged only if one of these proofs holds:
#   A. ancestry  — `git merge-base --is-ancestor <branch> <remote>/<base>` (merge commit / fast-forward)
#   B. PR state  — the hosting service reports the branch's PR/MR as MERGED, AND the branch tip
#                  still equals the PR's head commit (no commits were added after the merge)
# Anything else is KEPT. With --pr-provider none, proof B is unavailable, so squash-merged
# branches are reported "not proven merged" and kept — never guessed.
#
# Deletion:
#   local,  proof A → git branch -d   (safe delete)
#   local,  proof B → git branch -D   (force is allowed ONLY because the PR state proved the merge)
#   remote, proof B → git push --force-with-lease=<ref>:<tip> <remote> :<ref>
#                     (remote scope uses PR state only: a freshly pushed branch with no commits is
#                     an "ancestor" too, so ancestry is not proof enough to delete someone's remote
#                     branch. The lease means a push that lands after the scan keeps the branch.)
# Never touched: the base branch, protected branches (git config playbook.protectedBranches,
# default "main master", plus every --protect), branches checked out in any worktree, and the
# current branch. If a local delete fails, the matching remote branch is left alone too.
#
# Usage:
#   cleanup-merged-branches.sh [options]
#
# Options:
#   --scope local|remote|all   which branches to consider            (default: local)
#   --base <branch>            integration branch                     (default: main)
#   --remote <name>            remote name                            (default: origin)
#   --prefix <glob>            only branches matching this shell glob, e.g. 'alex/*'
#   --protect <glob>           never delete branches matching this glob (repeatable), e.g. 'release/*'
#   --pr-provider gh|glab|none how to read PR/MR state                (default: gh if installed, else none)
#   --no-fetch                 skip `git fetch --prune <remote>` at start
#   --apply                    actually delete (otherwise dry-run)
#   --yes                      don't prompt for confirmation (required with --apply when stdin is not a TTY)
#   -h, --help                 show this help
#
# Exit codes: 0 = success · 1 = at least one deletion failed · 2 = usage / environment error
#
# Requirements: bash 3.2+, git. Optional: gh (GitHub CLI) or glab (GitLab CLI) + jq for glab.

set -euo pipefail

SCOPE=local
BASE=main
REMOTE=origin
PREFIX='*'
PROVIDER=''
FETCH=1
APPLY=0
YES=0
PROTECT=''   # newline-separated globs from --protect

usage() { sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'; }
die()   { echo "error: $*" >&2; exit 2; }

while [ $# -gt 0 ]; do
  case "$1" in
    --scope|--base|--remote|--prefix|--protect|--pr-provider)
      [ $# -ge 2 ] && [ -n "$2" ] && [ "${2#-}" = "$2" ] || die "$1 needs a value (see --help)"
      case "$1" in
        --scope)       SCOPE="$2" ;;
        --base)        BASE="$2" ;;
        --remote)      REMOTE="$2" ;;
        --prefix)      PREFIX="$2" ;;
        --protect)     PROTECT="${PROTECT}$2
" ;;
        --pr-provider) PROVIDER="$2" ;;
      esac
      shift 2 ;;
    --no-fetch)     FETCH=0; shift ;;
    --apply)        APPLY=1; shift ;;
    --yes|-y)       YES=1; shift ;;
    -h|--help)      usage; exit 0 ;;
    *)              die "unknown option: $1 (see --help)" ;;
  esac
done

case "$SCOPE" in local|remote|all) ;; *) die "--scope must be local, remote, or all" ;; esac

git rev-parse --git-dir >/dev/null 2>&1 || die "not inside a git repository"

# Same key as the pre-push hook, so "protected" means one thing everywhere.
PROTECTED="$({ git config --get playbook.protectedBranches 2>/dev/null || echo 'main master'; } | tr ' ' '\n')
$BASE
$PROTECT"

if [ -z "$PROVIDER" ]; then
  if command -v gh >/dev/null 2>&1; then PROVIDER=gh; else PROVIDER=none; fi
fi
case "$PROVIDER" in
  gh)   command -v gh   >/dev/null 2>&1 || die "--pr-provider gh but 'gh' is not installed" ;;
  glab) command -v glab >/dev/null 2>&1 || die "--pr-provider glab but 'glab' is not installed"
        command -v jq   >/dev/null 2>&1 || die "--pr-provider glab needs 'jq'" ;;
  none) ;;
  *)    die "--pr-provider must be gh, glab, or none" ;;
esac

if [ "$APPLY" -eq 1 ] && [ "$YES" -eq 0 ] && [ ! -t 0 ]; then
  die "--apply without --yes needs an interactive terminal"
fi

if [ "$FETCH" -eq 1 ]; then
  git fetch --prune --quiet "$REMOTE" || die "git fetch --prune $REMOTE failed"
fi

if git rev-parse --verify --quiet "refs/remotes/$REMOTE/$BASE" >/dev/null; then
  BASE_REF="refs/remotes/$REMOTE/$BASE"
elif git rev-parse --verify --quiet "refs/heads/$BASE" >/dev/null; then
  BASE_REF="refs/heads/$BASE"
  echo "warning: $REMOTE/$BASE not found; comparing against local $BASE" >&2
else
  die "base branch '$BASE' not found locally or on $REMOTE"
fi

CURRENT="$(git symbolic-ref --quiet --short HEAD 2>/dev/null || true)"
# Branches checked out in any worktree (newline-separated).
WT_BRANCHES="$(git worktree list --porcelain | sed -n 's#^branch refs/heads/##p')"

in_list() { # in_list <needle> <newline-separated list>
  printf '%s\n' "$2" | grep -Fxq -- "$1"
}

matches_prefix() { # shell-glob match
  # shellcheck disable=SC2254
  case "$1" in $PREFIX) return 0 ;; *) return 1 ;; esac
}

is_protected() { # glob match against every entry of $PROTECTED
  local p
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    # shellcheck disable=SC2254
    case "$1" in $p) return 0 ;; esac
  done <<EOF
$PROTECTED
EOF
  return 1
}

# pr_head <branch> → prints the head SHA of the branch's MERGED PR/MR, or nothing.
pr_head() {
  local br="$1" out state sha
  case "$PROVIDER" in
    gh)
      out="$(gh pr view "$br" --json state,headRefOid --jq '.state + " " + .headRefOid' 2>/dev/null || true)"
      state="${out%% *}"; sha="${out#* }"
      [ "$state" = MERGED ] && printf '%s\n' "$sha" ;;
    glab)
      out="$(glab mr view "$br" --output json 2>/dev/null || true)"
      [ -n "$out" ] || return 0
      state="$(printf '%s' "$out" | jq -r '.state // empty')"
      sha="$(printf '%s' "$out" | jq -r '.sha // empty')"
      [ "$state" = merged ] && printf '%s\n' "$sha" ;;
    none) ;;
  esac
  return 0
}

# proof <ref> <branch> <scope> → prints "ancestor" | "pr-merged" | "pr-merged-but-moved" | ""
proof() {
  local ref="$1" br="$2" scope="$3" tip head
  tip="$(git rev-parse "$ref")"
  if [ "$scope" = local ] && git merge-base --is-ancestor "$ref" "$BASE_REF" 2>/dev/null; then
    echo ancestor; return 0
  fi
  head="$(pr_head "$br")"
  if [ -n "$head" ]; then
    if [ "$head" = "$tip" ]; then echo pr-merged; else echo pr-merged-but-moved; fi
  fi
  return 0
}

DELETE_LIST=''   # lines: "<scope> <branch> <proof> <tip-sha>"

note_keep() { printf '  KEEP    [%s] %-40s %s\n' "$1" "$2" "$3"; }

consider() { # consider <scope> <ref> <branch>
  local scope="$1" ref="$2" br="$3" p
  matches_prefix "$br" || return 0
  if is_protected "$br"; then note_keep "$scope" "$br" "(base or protected branch)"; return 0; fi
  if [ "$scope" = local ]; then
    if [ "$br" = "$CURRENT" ]; then note_keep local "$br" "(current branch)"; return 0; fi
    if in_list "$br" "$WT_BRANCHES"; then note_keep local "$br" "(checked out in a worktree)"; return 0; fi
  fi
  p="$(proof "$ref" "$br" "$scope")"
  case "$p" in
    ancestor|pr-merged)
      DELETE_LIST="${DELETE_LIST}${scope} ${br} ${p} $(git rev-parse "$ref")
"
      printf '  DELETE  [%s] %-40s (%s)\n' "$scope" "$br" "$p" ;;
    pr-merged-but-moved)
      note_keep "$scope" "$br" "(PR merged, but branch has commits after the merged head)" ;;
    *)
      if [ "$PROVIDER" = none ]; then
        note_keep "$scope" "$br" "(not proven merged; no PR provider, so squash merges are undetectable)"
      elif [ "$scope" = remote ]; then
        note_keep "$scope" "$br" "(no merged PR found; remote deletes need PR proof)"
      else
        note_keep "$scope" "$br" "(not merged: not an ancestor of $BASE_REF, no merged PR)"
      fi ;;
  esac
}

echo "Base: $BASE_REF · remote: $REMOTE · scope: $SCOPE · prefix: $PREFIX · PR provider: $PROVIDER"
[ "$APPLY" -eq 1 ] || echo "(dry run — nothing will be deleted; add --apply to act)"
echo

if [ "$SCOPE" = local ] || [ "$SCOPE" = all ]; then
  while IFS= read -r br; do
    [ -n "$br" ] && consider local "refs/heads/$br" "$br"
  done <<EOF
$(git for-each-ref --format='%(refname:lstrip=2)' refs/heads/)
EOF
fi

if [ "$SCOPE" = remote ] || [ "$SCOPE" = all ]; then
  while IFS= read -r br; do
    [ -n "$br" ] || continue
    [ "$br" = HEAD ] && continue
    consider remote "refs/remotes/$REMOTE/$br" "$br"
  done <<EOF
$(git for-each-ref --format='%(refname:lstrip=3)' "refs/remotes/$REMOTE/")
EOF
fi

echo
if [ -z "$DELETE_LIST" ]; then
  echo "Nothing to delete."
  exit 0
fi
[ "$APPLY" -eq 1 ] || { echo "Dry run complete."; exit 0; }

if [ "$YES" -eq 0 ]; then
  printf 'Delete the branches marked DELETE above? [y/N] '
  read -r answer
  case "$answer" in y|Y|yes|YES) ;; *) echo "Aborted."; exit 0 ;; esac
fi

FAILED=0
LOCAL_FAILED=''
# Locals first, so a failed local delete can veto the matching remote delete.
for pass in local remote; do
  while IFS=' ' read -r scope br p tip; do
    [ -n "${scope:-}" ] && [ "$scope" = "$pass" ] || continue
    if [ "$scope" = local ]; then
      if [ "$p" = ancestor ]; then flag=-d; else flag=-D; fi
      if git branch "$flag" "$br" >/dev/null 2>&1; then
        echo "  deleted [local]  $br (git branch $flag)"
      else
        echo "  SKIPPED [local]  $br (git branch $flag refused)" >&2
        LOCAL_FAILED="${LOCAL_FAILED}${br}
"
        FAILED=1
      fi
    else
      if in_list "$br" "$LOCAL_FAILED"; then
        echo "  SKIPPED [remote] $br (local delete failed; leaving remote too)" >&2
        continue
      fi
      if git push --quiet --force-with-lease="refs/heads/$br:$tip" "$REMOTE" ":refs/heads/$br" >/dev/null 2>&1; then
        echo "  deleted [remote] $REMOTE/$br (was $tip)"
      else
        echo "  FAILED  [remote] $REMOTE/$br (moved since the scan, or push refused)" >&2
        FAILED=1
      fi
    fi
  done <<EOF
$DELETE_LIST
EOF
done

exit "$FAILED"
