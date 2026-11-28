# 01 — Planning & Spec

Most agent failures are spec failures. The agent built what it was told, the telling was vague, and nobody noticed until the review. This chapter covers what to write *before* any code.

## 1. The kickoff header

Start every non-trivial task with four lines (template: [`templates/kickoff-header.md`](templates/kickoff-header.md)):

```text
Target:        <where: repo / branch / environment / file scope>
Done means:    <a check that would FAIL if the effect were absent>
Constraints:   Always: ... | Ask first: ... | Never: ...
Verification I expect back: <the evidence you'll paste, not "I tested it">
```

### "Done means" is a check, not a deliverable

| Deliverable (weak) | Check (strong) |
|---|---|
| "Add a Resolve button" | "Clicking Resolve moves the row to Resolved and the open-count badge drops by 1. An automated UI test asserts both." |
| "Fix the seeding bug" | "Seeding completes with 30 rows (queried back), and a forced failure in step 3 shows the real error text, not a generic 'failed'." |
| "Make it faster" | "p95 latency of `/search` drops below 400 ms in a 20-run benchmark, measured before and after." |
| "Build the report" | "Running the report returns more than 0 rows and the totals match a direct query." |

If you can't write the check, you don't understand the task well enough to delegate it. Find out what "working" looks like first.

### Constraints are spec, not corrections

A constraint that would change the approach ("the UI must be keyboard-only accessible", "don't add a dependency", "this must run in a browserless CI") belongs in the header. If it arrives mid-build, it usually turns into a redesign. Sort constraints into three tiers:

- **Always:** things the agent does without asking (run the linter, stay on its branch).
- **Ask first:** things it may do with approval (add a dependency, change a public interface, touch a shared environment).
- **Never:** hard stops (push to main, read secrets, delete data outside a scratch directory).

### Assumptions up front

Ask the agent to list its assumptions before it starts ("I'm assuming the API returns paginated results; I'm assuming the existing schema has an `updated_at` column"). Wrong assumptions are cheap to fix at minute one and expensive at hour four.

### Common rationalizations, and the answer to each

| "We don't need a spec because…" | Answer |
|---|---|
| "This is simple." | Simple tasks have the shortest specs. Write the one line. |
| "I'll define done once I see it." | Then you'll accept whatever you see. Define it now and revise it deliberately. |
| "It slows us down." | Writing four lines takes two minutes. Rebuilding the wrong thing takes hours. |
| "The target is obvious." | Obvious to you. The agent may be in a different directory, branch, or environment. |
| "Requirements will change." | Then change the header when they do. A changed spec beats no spec. |

**Anti-patterns:** firing all four questions at a collaborator in one wall of text; accepting a vague *Done means* ("it works"); guessing the target environment; over-scaffolding a five-minute task.

## 2. Size the process to the shape of the work

Not everything needs the full machinery.

| Shape | Process |
|---|---|
| Trivial (typo, one-line config, copy fix) | No header. Just do it on a branch. |
| Single-track feature | Kickoff header → plan → build → verify against *Done means*. |
| Multi-track or multi-agent | Header → contract freeze → waves → integration ([ch. 05](05-parallel-and-multi-agent-work.md)). |
| Touches a shared environment | Add the reconciling-deploy steps ([ch. 08](08-shared-environments.md)). |

## 3. Spike the riskiest primitive before scaffolding

**Rule:** if a feature rests on an integration primitive (an embed, an external API, a cross-system handoff, a platform capability you haven't used before), prove that primitive with the smallest throwaway test before writing the plan, mockups, config, or code around it.

- The spike answers one question: *can this primitive do what the design needs, in this environment?*
- Time-box it (minutes to an hour). Throw the code away.
- **Look for the native option first.** Before building a custom integration, check whether the platform already does the job.

A failed spike kills a design you never had to build. A failed integration discovered after scaffolding kills a week.

## 4. Reconcile the plan when its environment differs from the target

Plans are grounded in observations: "the table has these columns", "the API returns this", "the feature flag is on". If you researched in environment X and will deliver into environment Y, **re-check the plan's key assumptions in Y before building.** Re-scope explicitly if they differ, and record the change in the decision log.

## 5. Measure before optimizing

Don't optimize a number you haven't measured. Take a baseline with a real tool (a benchmark harness, a profiler, timing from logs), state the target in *Done means*, and re-measure after. Treat a figure from a chat message or a hunch as unverified.

---

## Why

> **The embed that couldn't.** A build planned around embedding a third-party page inside the platform's UI. Mockups, configuration and half the integration were written before anyone tried the embed, and the platform's content security policy blocked it. The platform also had a native component that did the job. A ten-minute spike would have found both facts on day one.

> **The 55-second latency that was 5.** A performance task was scoped around a "55-second response time" quoted in a thread. A measurement showed about 5 seconds. The figure had a typo, and the "optimization" plan was scoped for a problem ten times larger than the real one.

> **Planned in one environment, shipped to another.** A plan was researched against a development environment, then delivered to a different one with different data and enabled features. The scope was redone four times mid-build. One pass re-checking the plan's assumptions in the target environment would have caught every difference up front.

## Checklist

- [ ] Kickoff header written. *Done means* is a check that can fail.
- [ ] Constraints sorted into Always / Ask first / Never.
- [ ] Assumptions listed and confirmed.
- [ ] Riskiest primitive spiked; native alternative checked.
- [ ] Plan assumptions re-verified in the *target* environment.
- [ ] Any performance goal has a measured baseline.
