# 07 — Testing

Agents write tests quickly, and the tests confirm whatever the agent built. The rules here make tests that fail when the code is wrong.

## 1. Assert the contract, not the implementation

**A test that passes for both the buggy and the fixed code tests nothing.**

- Assert **what the caller is promised** (the output, the persisted state, the response), not how the code gets there (which private method ran, which mock was called how many times).
- **Never assert the bug.** If a test was written by watching what the code did, it may lock in a defect. Read each assertion and ask: *is this the requirement, or just what happened?*
- **Don't assert mutable configuration.** A test that asserts "the threshold is 50" breaks when someone tunes the threshold, and tells you nothing about the behavior. Assert the behavior *relative to* the configured value.

## 2. Every UI control proves its effect

For any web UI, the automated suite must prove that **every interactive control** does what it's for:

- The right handler or endpoint runs.
- State and DOM update as specified.
- The right message (toast, banner, inline text) appears.
- **A failing action surfaces its real error**, never a false green or a generic message.

A control with no observable effect is a defect, and the suite must fail on it. That covers dead buttons, wrong endpoints, menus that open off-screen, and forms that submit nowhere.

UI test specs should **drive the browser only**: click, type, read the page. A spec that reaches around the UI to call the API directly isn't testing the UI.

## 3. Two-tier UAT

```mermaid
flowchart LR
    subgraph T1[Tier 1: mocked, runs in CI]
        S1[UI test] --> M[Mock seam<br/>fakes the API / subprocess / environment]
    end
    subgraph T2[Tier 2: live, opt-in]
        S2[UI test] --> R[Real environment]
        R --> SD[Seed] --> AS[Assert real values] --> TD[Teardown] --> CF[Confirm deletion<br/>by query]
    end
```

- **Tier 1 (mocked)** runs on every push. Put the environment, network, and subprocess I/O behind a **mock seam** (one module that every external call goes through) so the suite runs without credentials. It catches logic and wiring bugs.
- **Tier 2 (live)** runs on demand against a real environment: seed data, drive the UI, assert *real* values, then tear down and **confirm the teardown with a query**. It catches everything the mock hides: auth, data shape, limits, environment variables, real error formats.
- **Report which tier ran.** "Tests pass" with only Tier 1 is a weaker claim than "both tiers pass." Say which.

## 4. The full suite is the gate

A test that passes alone and fails in the full run has **leaked shared state**: a module-level mock, a global registry, a cached singleton, a database row, an environment variable. The full-suite run is the gate, not the single-file run.

- Reset shared mocks between tests, or provide **one shared mock** through the test runner's module mapping instead of per-file ad-hoc mocks.
- Running tests in random order surfaces order-dependence early.

## 5. Production-boundary fidelity

Tests must respect the same boundaries production does.

- **One transaction per user action.** If each click in production is its own request, transaction, or process, a test that does three "clicks" in one transaction can pass while production fails.
- **Mocks must respect uniqueness.** If a mock returns a value that lands in a unique-key column, a constant value fails on the second insert. A per-process counter collides on the first call of every *new* process. Compose globally unique values (prefix + timestamp + sequence), create **at least two** records in the test, and assert they're **pairwise distinct**.
- **Test through the real entry point** (the real controller, the real handler) in a fresh transaction, not by calling the inner function directly.

## 6. Reconcile fixtures against reality

Before writing a seed, fixture, or filter, **query the real environment** for the values it actually holds: status names, enum values, nullable fields, the real distribution. A seed that filters on a status the environment doesn't use produces zero rows, and a test that only checks "no exception" stays green.

## 7. Mutation testing, by risk tier

Mutation testing (e.g. [Stryker](https://stryker-mutator.io/) for JS/TS, or language equivalents) makes small changes to your code (flips `<` to `<=`, negates a condition, removes a return) and checks whether any test fails. A **surviving mutant** is a bug your suite wouldn't catch.

Spend mutation effort where wrong output means a wrong decision:

| Tier | What | Mutation budget |
|---|---|---|
| **A: decision logic** | Pricing, eligibility, routing, access, money, anything that picks an outcome | Full gate; every survivor gets a test or a written "equivalent" note |
| **B: glue code** | Adapters, mappers, request builders | 5–8 targeted mutants |
| **C: UI behavior** | Handlers, state transitions, conditional rendering | 10–15 targeted mutants |
| **D: cosmetic** | CSS classes, ARIA labels, copy, date formatting (unless they're requirements) | None |

- **Time-box it.** Target about 3 minutes per run. One pass, then re-run only the survivors after adding tests.
- **Pick mutants while planning**, from the decision points in the spec, not after the fact.
- **Keep a yield log:** mutants run, survivors, how many survivors were real gaps, how many were equivalent. Low yield in a tier means you can lower its budget.
- **Manual mutation** works anywhere there's no tool: flip a boundary, negate a condition, no-op a return, run the tests, confirm one fails, revert.
- **Offer mutation testing; don't add it silently.** It changes the project's tooling and CI time. Propose it, then add it when agreed.

## 8. Static analysis is part of the suite

Every language in the repo gets its linter or type checker in the `check` script (ESLint, ruff, `go vet`, `shellcheck`, and so on). If a codebase has none, scaffolding one is in scope. Run it before claiming done.

---

## Why

> **The constant ID.** A mock booking service returned the same reference number every time, and that number went into a unique-key column. The first fix used a per-process counter. It passed 53 of 53 tests, then failed on the next live click: each click was a new transaction, so the counter restarted at 1 every time. Only a fresh-transaction run through the real controller caught it. The regression test now books twice and asserts the two IDs differ.

> **The test that asserted the bug.** A "reset" button hit a platform limit and silently did nothing at real data volume. Its test, written by observing behavior, asserted the do-nothing result. Green suite, dead button. The fix began with rewriting the test to assert the contract (all rows reset), which made it fail. Only then was the code changed.

> **Passes alone, fails together.** A UI test passed in isolation and failed in the full run. Two test files each registered their own mock of a navigation module, and the second registration leaked into the first file's tests. One shared mock, provided through the test runner's module mapping, fixed it for good.

## Checklist

- [ ] Assertions are on the contract; none asserts observed-but-wrong behavior.
- [ ] Every UI control has a test proving its effect; failures surface real errors.
- [ ] Tier 1 (mocked) runs in CI; Tier 2 (live) run and torn down, deletion confirmed.
- [ ] Full suite green, not just the changed file.
- [ ] One transaction per user action; unique-key mocks checked with at least 2 records.
- [ ] Fixtures reconciled against a live query.
- [ ] Mutation budget applied by tier; survivors resolved or documented.
- [ ] Linter / type checker clean.
