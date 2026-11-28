<!-- Save as .github/pull_request_template.md (or your host's equivalent). See ch. 02 §6. -->

## What & why

<!-- Two sentences: what changed, and the reason. -->

## Relationships

- **Depends on:** <!-- PRs that must merge first, or "none" -->
- **Blocks:** <!-- PRs waiting on this one -->
- **Conflicts with:** <!-- open PRs touching the same files -->
- **Base SHA:** <!-- origin/main SHA this branch was created from -->

## Done means → evidence

<!-- Paste the kickoff header's "Done means" line, then the ACTUAL output proving it. -->

```text
<command output>
```

- [ ] Negative control run (the check fails without the change)
- [ ] Full test suite green: tier 1 (mocked) / tier 2 (live), whichever applies
- [ ] Linters / type checks clean
- [ ] Live environment verified (if applicable): <how>

## Deferred

<!-- Anything consciously not done, with a link to the deferral ledger entry. -->

## Reviewer notes

<!-- Where to look first; anything risky; decision-log entries that need a human eye. -->
