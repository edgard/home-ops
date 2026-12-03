# Platform namespace backup

Purpose: protect the Grafana database and VictoriaMetrics history in the namespace Restic snapshot.
Status: current. Reviewed against: `9d6b1801` and this revision.

The daily Restic job verifies each claim is mounted read-only from ZFS and
copies its live files. Grafana can write to SQLite and VictoriaMetrics can merge or
replace files during the scan, so a backup can capture files from different
moments. Both applications restore from `data/` under their usual claim
paths. Use the full snapshot ID in the [restore runbook](../../operations/restic-backup-restore.md).

The backup uses the internal Restic service and a namespace-scoped secret.
After recovery, sign in to Grafana, verify the uptime dashboard, and query
VictoriaMetrics at a timestamp preceding the backup.

## Sources

- [Application](../../../../apps/platform-system/platform-system-backup/app.yaml)
- [Backup job](../../../../apps/platform-system/platform-system-backup/values.yaml)

## Related pages

- [Backup and recovery](../../architecture/backup-recovery.md)
- [Restic runbook](../../operations/restic-backup-restore.md)
