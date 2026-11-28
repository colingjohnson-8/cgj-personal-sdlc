# Kickoff Header

Paste this at the top of any non-trivial task, whether you're giving it to an agent, a teammate, or yourself. See [ch. 01](../01-planning-and-spec.md).

```text
Target:
  <repo / branch / environment / file scope, e.g. "repo `billing`, branch `alex/feat/proration`,
   files under src/proration/** and tests/proration/**; no environment deploys">

Done means:
  <one or more CHECKS that would FAIL if the effect were absent, e.g.
   "`npm test -- proration` passes, and a new test asserting a mid-cycle upgrade bills 15/30 of
    the price fails when the proration line is removed">

Constraints:
  Always:    <e.g. run `npm run check` before committing; stay on the branch above>
  Ask first: <e.g. adding a dependency; changing the public Invoice type>
  Never:     <e.g. push to main; edit src/legacy/**; read .env files>

Verification I expect back:
  <the evidence to paste, e.g. "test output, the negative-control run showing the new test
   failing without the fix, and `git log --oneline origin/main..HEAD`">
```

## Before you send it

- [ ] *Done means* is a **check**, not a deliverable ("returns 15 rows", not "build the query").
- [ ] At least one check would **fail on the buggy code**.
- [ ] *Target* names the environment explicitly, even if it's "none."
- [ ] Constraints that would change the approach are here, not saved for later.
- [ ] Asked for the agent's **assumptions** before it starts.

## Deliverable → check

| Deliverable (weak) | Check (strong) |
|---|---|
| Add a Resolve button | Clicking Resolve moves the row to Resolved and the badge count drops by 1, asserted by a UI test |
| Fix the import bug | Importing `sample.csv` yields 30 rows (queried), and a malformed row shows its line number in the error |
| Make search faster | p95 of `/search` < 400 ms over 20 runs, baseline recorded first |
