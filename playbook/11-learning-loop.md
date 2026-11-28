# 11 — Learning Loop

Every rule in this playbook started as a surprise. This chapter is about turning surprises into rules quickly, and keeping them where the next project will find them.

## 1. Retrospectives ship assets

**Rule:** a retrospective isn't finished until it lands at least one asset: a rule, a template, a hook, a lint pattern, a checklist item, or an edit to the agent instructions file. A retro that only describes problems leaves the next project to rediscover them.

Use [`templates/retrospective.md`](templates/retrospective.md), which has three parts:

1. **Lessons learned:** what happened, with **evidence** (commit SHAs, PR links, log excerpts, feedback quotes). No evidence, no lesson.
2. **Moving faster:** Start / Stop / Do differently.
3. **Recommendations and assets:** each recommendation maps to a concrete asset, a location, and a status (shipped / proposed / declined).

### When to run one

- The work spanned many sessions or versions.
- The same failure showed up more than once.
- A process fix seems warranted.
- A near-miss: something almost shipped broken.

For a single incident, a short post-mortem is enough. Still ship the asset.

## 2. One home for durable lessons

**Rule:** cross-project lessons live in **one project-independent place** (a team playbook repo, a wiki space, a shared instructions file), never only inside the project that produced them.

A lesson filed in a project's repo disappears when the project ends. The next project, in another repo, never sees it.

- **Promote a rule the first time you see it.** If a piece of feedback is really a general rule for your project (one team's examples: "never show green for an unresolved state", "no internal enum names in UI text"), move it to the durable home immediately. Don't wait for the third occurrence.
- **Keep project-specific detail in the project.** The durable version states the principle and links to the story.

## 3. Progressive formality

Not every idea is a rule yet. Let ideas mature:

```mermaid
flowchart LR
    B[Brainstorm<br/>a note, a hunch] --> P[Proposal<br/>written, with a why]
    P --> E[Experiment<br/>tried on one project]
    E --> G[Governance<br/>a rule, with a why + a check]
    E -->|didn't help| X[Retired, with a note why]
```

Write down where each idea sits. Treating an untested idea as a rule breeds cargo-cult process; never writing down a proven one wastes the lesson.

## 4. Be honest about enforcement

For every rule, record whether it's **cooperative** (an instruction the agent usually follows) or **enforced** (a hook, permission rule, or CI gate) ([ch. 09 §1](09-guardrails-and-agent-config.md)). When a cooperative rule is broken twice with real cost, promote it to enforced.

## 5. Two recall gates

Lessons only help if someone looks them up at the right moment. Build in two triggers:

1. **The retry gate (failure-based).** After the *second* failure on the same operation, and before the third attempt, search the lessons store for keywords from the error. If a matching lesson exists, apply it instead of guessing.
2. **The authoring gate (before writing).** Before writing code in a category with known traps (data-mutating scripts, error handling around transactions, permission or sharing logic, anything that has bitten before), search the lessons for that category's keywords *first*.

The authoring gate matters because the retry gate never fires when *new* code reproduces a *known* trap on the first try. Turn the most frequent traps into advisory lint rules ([ch. 09 §4](09-guardrails-and-agent-config.md)) so the gate runs deterministically.

## 6. What a good lesson looks like

```markdown
---
name: swallowed-errors-in-seed-steps
type: lesson
---
**Symptom:** the seed reported "done" but zero rows existed.
**Root cause:** each step's error was caught and returned as `false`; the caller treated
`false` as "nothing to do."
**Fix:** propagate the step's error text to the caller and the UI; treat any step error as failure.
**How to avoid:** never convert an exception to a boolean. A failing action must show its
real error. Lint rule: `no-catch-return-false`.
**Related:** [[definition-of-done]], [[two-tier-uat]]
```

Symptom, root cause, fix, how to avoid it next time, and links. Skip lessons about typos, one-attempt fixes, or anything the error message already says.

---

## Why

> **The lesson in the wrong repo.** A thorough retrospective was written at the end of a long build, with real insights about testing and parallel work. It was filed inside that project's repository. Two months later a different project, in a different repo, hit three of the same problems. Nobody had seen the retro. Durable lessons now go to one shared home, and each project links to it.

> **The rule that regressed.** One team's UI used green to mean "resolved." Review caught one screen rendering an unresolved item in green. The screen was fixed, but the rule was never written down. The next screen, built weeks later, did it again. Promoting it to the shared UI guidelines and an advisory lint pattern the first time would have saved a second round of review.

## Checklist

- [ ] Retro written with evidence for every lesson.
- [ ] At least one asset shipped (rule / template / hook / lint / instruction edit).
- [ ] General rules promoted to the shared home on first sighting.
- [ ] Each rule labelled cooperative or enforced.
- [ ] Retry gate and authoring gate built into the workflow.
- [ ] Lessons follow symptom / root cause / fix / how to avoid / links.
