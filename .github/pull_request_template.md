## What & why

<!-- Two sentences: what changed, and the reason. -->

## Done means → evidence

<!-- Paste the kickoff header's "Done means" line, then the ACTUAL output proving it. -->

```text
<command output>
```

- [ ] Negative control run (the check fails without the change)
- [ ] Check command / tests green (paste output above, not "tests pass")
- [ ] `git status` clean and `git log origin/main..HEAD` shows the expected commits
- [ ] Live/local app verified, if applicable: <how>

## Not verified / deferred

<!-- What you did NOT check, and anything consciously left for later. -->

## Rollback

<!-- After squash-merge, `git revert <sha>` on a branch undoes this. Anything else needed? -->
