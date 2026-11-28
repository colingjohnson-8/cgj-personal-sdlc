# Rollback plan: __NAME__

Fill this in before a risky release, and rehearse it once while nothing is broken.

## Fast path: put the last good version back

```bash
git tag --list 'v*' --sort=-v:refname | head -5   # find the last good tag
# Hosting: point the host at that tag (or re-run its deploy for it).
# Local-only app: git switch --detach <tag> and open it from there; then switch back to main.
```

## Clean path: undo the change on main (history stays intact)

```bash
git fetch origin --prune
git switch -c fix/revert-<topic> origin/main
git revert <bad-squash-sha>
git push -u origin HEAD && gh pr create --fill
# merge the PR, then tag a new patch release
```

## Data rollback

Code rollback does NOT restore data. Where the data lives and where the backups are:

- Live data: `<fill in>`
- Latest backup: `<fill in path + date>`
- Restore steps: `<fill in>`

## How to confirm it worked

- `<a check that tells "rolled back" apart from "still broken">`

Never: `git reset` on main, force-push, or a rewrite of pushed history.
