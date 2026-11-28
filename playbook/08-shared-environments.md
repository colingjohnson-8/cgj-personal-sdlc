# 08 — Shared Environments

Git merges text. Most runtime environments don't merge anything. When two parties deploy into the same mutable environment (a staging database, a shared cloud account, a Kubernetes cluster, a SaaS tenant's configuration, a CMS, a dashboard service), **the last write wins, per component**, and nobody gets a conflict warning.

This chapter applies whenever **someone else also deploys to the environment you're deploying to.**

## 1. The environment is the source of truth

Your repo describes what *you* think should be live. The environment holds what *is* live, including your colleague's deploy from an hour ago that isn't in your repo. Deploying straight from your repo overwrites their work without telling you.

## 2. Additive changes vs shared surfaces

Classify every component you're about to deploy:

| Class | Examples | Rule |
|---|---|---|
| **Additive** | A new table, column, function, service, or Terraform module you created; your own IAM role | Deploy freely. Separate artifacts can't overwrite anyone. |
| **Shared surface** | A single resource that several parties edit and the platform can't merge: a dashboard JSON, an IAM policy document, a CMS page, a load-balancer routing table, a feature-flag set, a ConfigMap several services read | **One owner.** Hand them your piece and let them place it. Never export their copy, add your change, and push it back. |

If you need your piece in someone else's dashboard or policy, send them the component and the placement instructions. Don't edit their copy, even "just one line."

## 3. The reconciling deployer

```mermaid
flowchart TD
    A[1. Announce + lock<br/>log, message, state lock] --> S[2. Snapshot<br/>capture current live state]
    S --> D[3. Diff & classify<br/>additive vs shared surface]
    D --> R[4. Write rollback plan<br/>from the snapshot]
    R --> P[5. Pre-check<br/>build / validate in your own environment]
    P --> G{6. Dry-run against<br/>the SHARED target}
    G -->|fails| STOP[Stop. Fix or hand off.]
    G -->|passes| AP[7. Apply<br/>exactly what was dry-run]
    AP --> V[8. Verify live<br/>queried state + exercised UI]
    V --> L[9. Log outcome]
```

1. **Announce, then lock.** Write the planned deploy in the shared deploy log *and* message the other parties directly. A log nobody reads isn't an announcement. Where the tool has a lock, let it hold one for the whole apply, and never force-unlock a lock someone else holds.
2. **Snapshot.** Capture the live state of everything you'll touch. This is both your diff baseline and your rollback.
3. **Diff and classify.** Compare your changes against the *live* state, not your repo's previous commit. Drift you didn't author is someone else's live work, and anything on a shared surface that you didn't author is a stop sign (see §2).
4. **Write the rollback plan** ([`REVERT.md` template](templates/REVERT.md)): the exact commands to get back to the snapshot, written *before* you deploy.
5. **Pre-check** in your own environment (build, unit tests, validation) to catch the cheap failures.
6. **Dry-run against the shared target. This is the gate.** A change can pass in your environment and fail in theirs (different data, versions, or installed components).
7. **Apply exactly what you dry-ran.** If the tool can save the plan, apply the saved plan, so a change someone made in between fails the apply instead of being overwritten.
8. **Verify live.** Query the state and exercise the real UI or API ([ch. 06](06-definition-of-done.md)). "Apply succeeded" isn't verification.
9. **Log** what shipped, what was verified, and where the rollback plan lives.

How the steps map onto common tools:

| Step | Terraform / OpenTofu | Database migrations | Kubernetes |
|---|---|---|---|
| 1. Lock | The backend's state lock, taken automatically by `plan` and `apply` | The tool's lock table (e.g. Liquibase's `DATABASECHANGELOGLOCK`) | None built in: the announcement is the lock |
| 2. Snapshot | `terraform state pull > pre-change.tfstate` | A backup or `pg_dump`, plus the current version (`flyway info`, `alembic current`) | `kubectl get <kind> <name> -o yaml > pre-change.yaml` |
| 3. Diff live | `terraform plan -refresh-only` shows drift others made | Pending migrations against the live schema-history table | `kubectl diff -f <dir>` |
| 6. Dry-run gate | `terraform plan -out=tfplan` against the shared state | `flyway validate`, `liquibase update-sql`, `alembic upgrade head --sql` | `kubectl apply --dry-run=server -f <dir>` |
| 7. Apply | `terraform apply tfplan`, which refuses a plan made stale by a later state change | The tool's migrate command | `kubectl apply -f <dir>` |
| Rollback | Revert the commit, then plan and apply again. Pushing the snapshot back with `state push` is a last resort | A tested down-migration; otherwise restore the backup | `kubectl apply -f pre-change.yaml`, or `kubectl rollout undo` for a Deployment |

## 4. Timing

- **Respect quiet hours.** If it's outside the other party's working hours, ask first or schedule for their morning. A broken shared environment at 9 pm becomes their 7 am emergency.
- **Don't deploy during their test run, load test, or release.** Ask.

## 5. Environment-portable code

- **Never hardcode environment-specific identifiers** (database row IDs, cloud account numbers, hostnames, tenant URLs). Look them up at runtime by a stable key (name, external ID, tag), or read them from config.
- **Config precedence:** command-line flag, then environment variable, then a defaults file. One documented order, everywhere.
- **Seeds are idempotent.** Running the seed twice yields the same state. Mark seeded records (a prefix, a tag, a batch ID) so teardown can find exactly what you created and nothing else.
- **Never guess the target.** If it's unclear which environment a command will hit, stop and confirm it (`<cli> whoami`, `<cli> config get target`). Wrong-environment deploys are among the costliest mistakes and the easiest to prevent.

---

## Why

> **The overwritten dashboard.** Two engineers deployed into the same staging environment. One exported a shared dashboard definition, added a panel, and imported it back, overwriting the second engineer's changes from that morning, which weren't in the first engineer's repo. Nothing errored. The second engineer found out during their next test run. Now shared surfaces have exactly one owner, and everyone else hands over components.

> **Green here, red there.** A change validated cleanly in the engineer's own environment and failed in the shared one, which had a newer version of a dependency installed. The dry-run against the *shared* target is now the gate; a pass in your own environment is only a pre-check.

## Checklist

- [ ] Announced in the log and directly to the other parties; tool lock held where one exists.
- [ ] Live state snapshotted; rollback plan written from it.
- [ ] Every component classified; no edits to someone else's shared surface.
- [ ] Dry-run against the **shared** target passed, and the apply used that exact plan.
- [ ] Applied inside agreed hours.
- [ ] Verified by query and by exercising the live UI or API.
- [ ] Outcome logged.
- [ ] No hardcoded environment IDs; seeds idempotent and tagged.
