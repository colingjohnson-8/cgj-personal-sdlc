# Rollback plan: <change name>, <YYYY-MM-DD>

Write this **before** applying a change to a shared environment. See [ch. 08](../08-shared-environments.md), which also maps each step to Terraform, database migrations and Kubernetes.

| | |
|---|---|
| **Environment** | `<name / account / tenant>` |
| **Change** | `<PR link / commit SHA>` |
| **Applied by** | `<role or handle>` |
| **Snapshot location** | `<path or artifact ID: state file, database backup, exported config>` |
| **Announced / locked** | `<deploy-log entry + message link; lock held, if the tool has one>` |

## Components touched

| Component | Class (additive / shared surface) | Pre-change state captured? |
|---|---|---|
| | | |

## How to revert

```bash
# Exact commands to restore the snapshot. Copy-pasteable, no placeholders left at apply time.
# e.g. git revert <sha> && terraform plan -out=rollback.tfplan && terraform apply rollback.tfplan
#      alembic downgrade <previous-revision>      (only if the down-migration was tested)
#      kubectl apply -f pre-change.yaml
```

## How to confirm the revert worked

```bash
# A query or check that distinguishes "reverted" from "still changed"
```

## Notes

- Additive components can usually be removed independently. List them in dependency order (dependents first).
- Shared surfaces are restored **only** from the snapshot, never re-derived from your repo.
