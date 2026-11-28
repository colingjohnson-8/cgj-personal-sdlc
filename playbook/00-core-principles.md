# 00 — Core Principles

The one-page version. Each principle links to the chapter that explains it.

## Plan

1. **Write the done-bar before the work starts.** Target / Done means / Constraints / Verification. *Done means* is a check that could fail ("the query returns 15 rows"), not a deliverable ("build the seed"). → [01](01-planning-and-spec.md)
2. **Constraints are spec, not corrections.** If a constraint would change the approach, it belongs in the header, not in a mid-build message. → [01](01-planning-and-spec.md)
3. **Spike the riskiest primitive before scaffolding around it.** Spend ten minutes proving the embed, API, or handoff works before spending a day building on it, and check whether the platform already does it natively. → [01](01-planning-and-spec.md)

## Source control

4. **Every writer gets its own branch and its own worktree, branched from a freshly fetched `origin/main`.** Isolate because concurrency is possible, not because the change is big. → [02](02-branching-and-commits.md), [03](03-worktrees-and-isolation.md)
5. **Isolation is not the same as a correct base.** A worktree stops writers from colliding. It doesn't stop you building on stale code. Pin the base SHA and verify it. → [03](03-worktrees-and-isolation.md)
6. **Main is reached only through a reviewed PR. Nothing pushed is ever rewritten.** Stage explicit paths, verify the branch before each commit, and commit or stash before you hand control back. → [02](02-branching-and-commits.md)
7. **Clean up as the last step of the task that merged it.** Squash-merges make `git branch --merged` lie. Prove a merge by ancestry or by PR state before you delete. → [04](04-merge-and-cleanup.md)

## Parallel work

8. **Freeze the contract, then fan out.** Parallel tracks build to a frozen interface and never edit it. An integrator owns shared files. Every autonomous decision goes in a log. → [05](05-parallel-and-multi-agent-work.md)
9. **An agent's summary describes intent, not what happened.** Check every "complete" against `git log`, `git status`, and the files on disk. → [05](05-parallel-and-multi-agent-work.md)

## Verify

10. **Deploy-succeeded ≠ tests-green ≠ done.** Done means the effect was observed, and an automated check would go red without it. Run a negative control: remove the mechanism and confirm the check fails. → [06](06-definition-of-done.md)
11. **A test that passes for both the buggy and the fixed code tests nothing.** Assert the contract, make every UI control prove its effect, and spend mutation testing where wrong output means a wrong decision. → [07](07-testing.md)

## Environments & guardrails

12. **In a shared environment, the environment is the source of truth.** Snapshot, diff, write a rollback plan, and dry-run against the real target before you apply. Each shared surface has exactly one owner. → [08](08-shared-environments.md)
13. **Make the dangerous things deterministic.** Hard-deny catastrophic commands and secret reads. Run advisory lint for known traps, and have each lint rule cite the lesson it enforces. → [09](09-guardrails-and-agent-config.md)

## Learn

14. **Retrospectives ship assets.** A retro that only describes problems isn't finished until it lands a rule, a template, or a hook. Durable lessons live in one project-independent home. → [11](11-learning-loop.md)
