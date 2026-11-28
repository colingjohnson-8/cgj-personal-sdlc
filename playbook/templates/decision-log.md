# Decision Log: <project / build name>

Every decision an agent or person made **without stopping to ask**. The operator reviews this first. See [ch. 05 §5](../05-parallel-and-multi-agent-work.md).

**Base SHA:** `<origin/main SHA the build started from>`
**Contract:** `<path to frozen contract file>`

| # | When | Who (track/agent) | Decision | Options considered | Why this one | Reversible? How | Needs review? |
|---|---|---|---|---|---|---|---|
| D1 | YYYY-MM-DD HH:MM | track-a | Used cursor pagination for `/items` | offset, cursor | Contract allows either; cursor is stable under inserts | Yes, swap the paginator in `items/list.ts` | No |
| D2 | | | | | | | |

## Stop rules (decisions that must NOT be made autonomously)

- Anything irreversible (data deletion, schema drops, publishing).
- Any change to the frozen contract.
- Any deploy to a shared environment.
- Any security- or access-relevant choice.
