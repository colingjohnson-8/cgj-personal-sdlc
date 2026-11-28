# 05 — Parallel & Multi-Agent Work

Several agents running at once can do a day's work in an hour, or produce a day's worth of merge conflicts. The difference is whether you designed the seams before you fanned out.

## 1. When to fan out, and when not to

**Fan out when:** there are three or more independent tracks, ownership boundaries are clear (different files, different domains), cross-track dependencies are few, and the time saved outweighs coordination overhead.

**Don't fan out when:** steps are sequential; tracks would edit the same files; the work needs frequent human input (logins, approvals); or the task is small enough that coordination costs more than it saves.

## 2. Freeze the contract first

**Rule:** before any parallel track starts, write down and freeze the interfaces between tracks (data shapes, function signatures, API routes, file formats, event names) in a contract file every track reads. Tracks build *to* the contract and **never edit it**. A change goes through the integrator, who updates the contract and tells every affected track.

Without a frozen contract, each track invents its own version of the interface and the integration step becomes a redesign.

## 3. Plan in waves (a DAG)

```mermaid
flowchart LR
    subgraph W0[Wave 0: serial]
        C[Contract freeze<br/>+ shared scaffolding]
    end
    subgraph W1[Wave 1: parallel]
        A[Track A<br/>data layer]
        B[Track B<br/>service layer]
        U[Track C<br/>UI]
    end
    subgraph W2[Wave 2: serial]
        I[Integrator merges<br/>in dependency order]
        V[End-to-end verify]
    end
    C --> A & B & U
    A & B & U --> I --> V
```

- **Wave 0** is serial: the contract, shared scaffolding, anything every track needs.
- **Middle waves** are parallel: independent tracks, each in its own worktree ([ch. 03](03-worktrees-and-isolation.md)) and on a branch carrying the track's owner prefix (`agent-data/feat/…`, `agent-ui/feat/…`). The prefix is mandatory here, not optional ([ch. 02 §2](02-branching-and-commits.md)): it's how the integrator and the cleanup sweep tell tracks apart.
- **The last wave** is serial: integrate in dependency order, then verify end to end ([ch. 04 §4](04-merge-and-cleanup.md)).

## 4. Ownership: zones, allowlists, and an integrator

Keep an ownership map (example: [`templates/ownership-map.example.json`](templates/ownership-map.example.json)) that sorts paths into zones:

| Zone | Meaning | Who edits |
|---|---|---|
| **owned** | Belongs to one track | That track only |
| **shared** | Several tracks read it; one writer at a time | The integrator, or whoever holds the lock |
| **frozen** | The contract and anything mid-integration | Nobody without integrator sign-off |
| **hot** | Frequently conflicting files (lockfiles, route tables, index files) | The integrator only |

- Each track's prompt includes a **path allowlist** (and optionally a denylist). The [pre-push hook](scripts/pre-push) can enforce the frozen zone from the same map.
- **The integrator owns shared and hot files.** Tracks that need a change there ask for it; they don't make it.
- **Conflict rule:** if merging `origin/main` into your branch conflicts in *your* files, resolve it. If it conflicts in *anyone else's*, run `git merge --abort` and escalate. Never "fix" another track's code to make your merge work. (Tracks update pushed branches by merging, not rebasing; [ch. 02](02-branching-and-commits.md).)

## 5. Autonomous decisions: act as if approved, log everything

Long unattended runs can't stop for every question. Let agents make reversible decisions *as if approved*, and make the decision visible:

- **Decision log** ([template](templates/decision-log.md)): every autonomous choice, with the options considered, the choice, the reason, and how to reverse it. The operator reads this first in the morning.
- **Deferral ledger** ([template](templates/deferral-ledger.md)): everything consciously *not* done (hardening, edge cases, production concerns) with a reason and a trigger for when it must be done. A deferral that isn't written down is a silent gap.
- **Stop rules:** list in advance what an agent must **not** decide alone: anything irreversible, anything touching a shared environment, any change to the frozen contract, any security-relevant choice. Those wait for a human.

## 6. Verify every self-report

**An agent's summary describes intent, not what happened.** "All tests pass, committed and pushed" means the agent *meant* to do those things. Check:

```bash
git -C ../repo-track-a log --oneline origin/main..HEAD   # are the commits there?
git -C ../repo-track-a status --short                    # anything uncommitted?
ls path/the/agent/says/it/created                        # does the file exist?
<the actual test command>                                # does it pass for you?
```

Treat a self-report as a claim to check, never as the evidence itself.

## 7. Freshness-aware review

When a reviewer (human or agent) reviews a branch, record **both** the reviewed SHA and the `origin/main` SHA it was compared against. If either moves before merge, the review is stale for whatever changed. Re-review the delta, not the whole thing.

## 8. Seams first when consolidating

When merging several prototypes or modules into one codebase, consolidate the **seams** (shared types, interfaces, config, and data contracts) before moving the bodies. If you move bodies first, each move breaks the others.

## 9. Hidden coupling between modules

In modular repos, track dependencies between modules explicitly:

- **HARD:** module A won't build or deploy without B.
- **SOFT:** A works without B but does more with it.
- **NONE.**

Prove "independent" modules really are by building or deploying each one alone. A whole-repo build hides hard dependencies, because everything is present.

---

## Why

> **The dead interface.** Module A implemented an interface owned by module B. The parallel plan treated them as independent, and the whole-repo build was green. When A was deployed on its own, it failed to compile. The dependency was also dead code: nothing called it. A per-module build gate would have caught it in the first wave.

> **"Complete" that wasn't.** A sub-agent reported "implemented, tested, committed." `git log` on its branch showed no new commits: the work was sitting uncommitted in its worktree, and the tests it "ran" had never been written. Checking against git took ten seconds and saved a broken integration.

## Checklist

- [ ] Fan-out justified (three or more independent tracks, clear ownership).
- [ ] Contract frozen and readable by every track.
- [ ] Waves planned; Wave 0 and the final wave serial.
- [ ] Ownership map written; each track has a path allowlist and an owner-prefixed branch.
- [ ] Integrator owns shared and hot files.
- [ ] Decision log and deferral ledger exist; stop rules stated.
- [ ] Every "complete" checked against `git log`, `git status`, and the filesystem.
- [ ] Reviews record both SHAs.
- [ ] "Independent" modules each build alone.
