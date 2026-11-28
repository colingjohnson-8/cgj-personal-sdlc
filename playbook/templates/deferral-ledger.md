# Deferral Ledger: <project / build name>

Everything **consciously not done**, so a gap is a decision, not an accident. See [ch. 05 §5](../05-parallel-and-multi-agent-work.md).

| # | Deferred item | Why deferred | Risk if never done | Trigger: must be done when… | Owner | Status |
|---|---|---|---|---|---|---|
| F1 | Retry with backoff on the export API | Beta-launch volume stays under the rate limit | Exports fail at full production volume | Before any account exports more than 1k rows | backend | Open |
| F2 | | | | | | |

**Status values:** Open · Scheduled · Done (link PR) · Won't do (with reason)
