# 06 — Definition of Done

The most expensive sentence in agent-assisted development is "Done and verified." This chapter defines what has to be true before anyone says it.

## 1. The core rule

> **A change is done only when its effect has been observed, and an automated check would fail if the effect were absent.**

These don't count as done:

| Signal | What it actually proves |
|---|---|
| "Deploy succeeded" | The artifact was accepted. Nothing about behavior. |
| "Tests are green" | The tests you wrote pass. Maybe they assert the wrong thing, or nothing. |
| "It looks right" | One path, once, through one pair of eyes. |
| "No errors in the log" | Errors may have been swallowed. |

## 2. Three gate questions

Before marking anything done, answer all three:

1. **Was the done-bar written first?** Was *Done means* in the kickoff header ([ch. 01](01-planning-and-spec.md)) a check, written before the work?
2. **Does a check assert the effect, not just the absence of an error?** "The row count is 30" asserts an effect. "The script exited 0" asserts the absence of an error.
3. **Would the check fail on the buggy code?** If you reverted the fix, or removed the feature, would the check go red? If you don't know, you haven't verified the check. See *negative controls*, below.

## 3. Baseline checklist (every change)

- [ ] *Done means* written up front, as a check.
- [ ] The effect is asserted by an automated check, against **queried state**, not the absence of an exception.
- [ ] Failures show their **real cause.** No `catch` that turns an error into `false`, a generic "failed", or (worst) a success message.
- [ ] The report back is truthful: what was verified, what wasn't, and what was skipped.
- [ ] Static analysis is clean (the language's linter, `shellcheck` for scripts, type checker).
- [ ] Committed on the correct branch; no secrets.

## 4. Negative controls

**A check you've only seen pass hasn't been tested.** Run a negative control: deliberately remove the mechanism and confirm the check fails.

- Testing an access rule? Remove the grant and confirm access drops.
- Testing a validation? Submit the invalid input and confirm rejection.
- Testing a gate script (linter, leak scan, pre-push hook)? Feed it a known-bad input and confirm it blocks.
- Testing a fix? Revert the fix and confirm the test fails, then restore it.

This applies to the gates themselves. A leak scanner that has never caught a leak, or a hook that has never blocked anything, may be checking nothing.

## 5. Exclude confounds before trusting a "pass"

A passing check can pass for the wrong reason. Before trusting it:

- **Start from a clean, restrictive baseline.** If the test user has admin rights, "the user can see the record" proves nothing about your access rule.
- **Look for the bypass.** Is there a broader grant, a cache, a fallback, a feature flag, or a default that would make the check pass anyway?
- **Before trusting a "deny", confirm the probe *could* succeed.** If the test user can't read that kind of record at all, "user can't see the record" proves nothing about isolation. You'd get the same result with no isolation in place.

## 6. UI changes

- **Every interactive control proves its effect** (the right handler runs, state and DOM update, the right message appears), checked by an automated UI test. See [ch. 07](07-testing.md).
- **Status signals are honest.** Whatever your UI uses to mean "good" or "done" is reserved for states that really are. For example, a team whose design system uses green for "resolved" must never render an unresolved item, or a failure the system swallowed, in green. Write your team's version of the rule down ([ch. 11](11-learning-loop.md)).
- **Verify the live build** after a hard refresh or a fresh session. Browsers and CDNs keep serving the old build after a successful deploy.

## 7. Code coupled to a real environment

Code that reads real databases, SaaS tenants, or production-shaped data needs more than a mocked suite:

- **Live smoke assertion:** call each real entry point against the target environment and assert on queried state.
- **Limits probe:** run against the full dataset size. Rate limits, timeouts, and quotas only bite at real volume.
- **Reconcile fixtures against a live query.** Before writing a seed or a fixture, query the real environment for the shapes and values it actually has.
- **One transaction per user action.** If each button click is its own request or transaction in production, the test must be too. See [ch. 07 §5](07-testing.md).

## 8. Delegated work

- Writing sub-agents run in isolated worktrees ([ch. 03](03-worktrees-and-isolation.md)).
- Every self-report is checked against `git log`, `git status`, and the filesystem ([ch. 05 §6](05-parallel-and-multi-agent-work.md)).
- "Done" from a sub-agent is a claim. The integrator's own check is the evidence.

## 9. Legitimate exceptions

- **Trivial changes** (typo, copy edit, single config value): verify by eye, then ship.
- **Non-deterministic surfaces** (LLM output, ranking): assert properties and ranges, or use evaluation sets, rather than exact values.
- **No live environment in CI:** that's the normal case, and [ch. 07 §3](07-testing.md) is built around it. The mocked tier, headless-browser UI tests included, runs in CI on every push. The live tier is opt-in and runs on demand with real credentials. Say which tier ran. (If your CI genuinely can't run a browser, run the mocked UI tests locally before merge and say that too.)

---

## Why

> **The access model that was retracted.** A per-team record visibility model was documented as "proven" and merged. Then it was retracted. The "owner can see it" pass came from a test user with a view-everything permission, and the parent records were publicly readable anyway. The "isolation works" result was just as hollow: the probe user had no read access to the object at all, so it would have seen nothing with or without isolation. Neither result tested the model. A clean baseline plus a negative control (remove the grant, and access should drop) would have caught both before merge.

> **The silent seed.** An inherited environment variable that forces color output corrupted a CLI's JSON output. The seeding step parsed the corrupted output, decided it had nothing to do, and returned `false`. The web UI showed an opaque non-error. Unit tests of the parsing logic were green throughout. Only a live run through the real UI surfaced it, and only because someone asked why the table was empty.

## Checklist

- [ ] All three gate questions answered "yes."
- [ ] Negative control run; the check went red without the mechanism.
- [ ] Confounds excluded (clean baseline, no bypass, the probe *could* succeed).
- [ ] Errors surface their real cause; status signals are honest.
- [ ] Live smoke + limits probe run for environment-coupled code.
- [ ] Report back says exactly what was and wasn't verified.
