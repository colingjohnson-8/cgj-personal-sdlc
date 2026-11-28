# Agentic SDLC Playbook

A stack-agnostic set of practices for building software with AI coding agents working beside you (or several of them working beside each other). It covers planning, source control, parallel work, verification, testing, shared environments, guardrails, and the learning loop that keeps the rules current.

Each rule comes from a real failure: a false-green test, a commit on the wrong branch, a clobbered deploy, a "done" that wasn't. The stories are anonymized. The lessons aren't specific to any language, cloud, or vendor.

> **Tools named here are examples, not requirements.** When a chapter says "e.g. `rg`, Playwright, Stryker", the *principle* is the rule. Substitute whatever your stack uses.

---

## Who this is for

- Engineers and solution builders using an AI coding agent (Claude Code, Codex, Cursor, Copilot agents, etc.) on real work.
- Teams where **more than one writer** (people, agents, CI jobs) touches the same repo or the same runtime environment.
- Anyone who has had an agent report "done and verified" on something that wasn't.

## How to adopt

You don't need all of it on day one.

**Minimum viable (one afternoon):**

1. Start every non-trivial task with the [kickoff header](templates/kickoff-header.md). `Done means` must be a *check*, not a deliverable. ([ch. 01](01-planning-and-spec.md), [ch. 06](06-definition-of-done.md))
2. Give every writer its own branch and worktree, branched from a freshly fetched `origin/main`. ([ch. 02](02-branching-and-commits.md), [ch. 03](03-worktrees-and-isolation.md))
3. Delete your branch as the last step of the task that merged it, and learn the squash-merge trap. ([ch. 04](04-merge-and-cleanup.md))
4. Install the [pre-push hook](scripts/pre-push) and a deny-list for catastrophic commands. ([ch. 09](09-guardrails-and-agent-config.md))

**Full adoption:** add parallel fan-out ([ch. 05](05-parallel-and-multi-agent-work.md)), the two-tier UAT and risk-tiered mutation gate ([ch. 07](07-testing.md)), the reconciling deployer for shared environments ([ch. 08](08-shared-environments.md)), and the retrospective-ships-assets loop ([ch. 11](11-learning-loop.md)).

## Contents

| # | Chapter | One-line summary |
|---|---------|------------------|
| 00 | [Core principles](00-core-principles.md) | The one-page version |
| 01 | [Planning & spec](01-planning-and-spec.md) | Kickoff header, assumptions up front, spike the risky primitive first |
| 02 | [Branching & commits](02-branching-and-commits.md) | Branch naming, fresh bases, explicit staging, PR-only path to main |
| 03 | [Worktrees & isolation](03-worktrees-and-isolation.md) | One writer per worktree; isolation is not the same as a correct base |
| 04 | [Merge & cleanup](04-merge-and-cleanup.md) | The squash-merge trap, safe deletes, dependency-ordered integration |
| 05 | [Parallel & multi-agent work](05-parallel-and-multi-agent-work.md) | Contract freeze, waves, ownership zones, decision logs, verifying self-reports |
| 06 | [Definition of done](06-definition-of-done.md) | Deploy-succeeded ≠ tests-green ≠ done; negative controls |
| 07 | [Testing](07-testing.md) | Every control proves its effect, two UAT tiers, risk-tiered mutation |
| 08 | [Shared environments](08-shared-environments.md) | When several parties deploy into one mutable environment |
| 09 | [Guardrails & agent config](09-guardrails-and-agent-config.md) | Permission models, blocking hooks, advisory lint, secrets hygiene |
| 10 | [Tooling principles](10-tooling-principles.md) | The principle behind each tool choice |
| 11 | [Learning loop](11-learning-loop.md) | Retrospectives that ship assets; one home for durable lessons |

**Templates:** [kickoff header](templates/kickoff-header.md) · [decision log](templates/decision-log.md) · [deferral ledger](templates/deferral-ledger.md) · [rollback plan (REVERT.md)](templates/REVERT.md) · [retrospective](templates/retrospective.md) · [pull request](templates/pull-request.md) · [agent instructions (AGENTS.md)](templates/AGENTS.md) · [ownership map](templates/ownership-map.example.json)

**Scripts:** [overview](scripts/README.md) · [`worktree.sh`](scripts/worktree.sh) · [`cleanup-merged-branches.sh`](scripts/cleanup-merged-branches.sh) · [`pre-push`](scripts/pre-push)

**Examples:** [Claude Code settings + hooks](examples/claude-code/README.md), one worked example of chapter 09.

## Conventions used in this playbook

- **"Agent"** means any automated writer: an AI coding agent, a sub-agent it spawns, a CI bot.
- **"Operator"** means the human directing the work and owning the final merge.
- **"Environment"** means a runtime the code is deployed into (a staging database, a cloud account, a SaaS tenant, a CMS). It isn't the repo.
- **Rule / Why / How to apply.** Most sections state the rule, the failure that produced it, and how to apply it.
- Diagrams are [mermaid](https://mermaid.js.org/), so they render on GitHub and in most editors.

## Attribution

- The kickoff-header framework's *Always / Ask-first / Never* constraint tiers and its "common rationalizations" table are adapted from [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) (MIT).
- Mutation testing references point at [Stryker](https://stryker-mutator.io/); Conventional Commits at [conventionalcommits.org](https://www.conventionalcommits.org/).
