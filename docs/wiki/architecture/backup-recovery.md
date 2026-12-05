# Backup and recovery

Purpose: connect deployed backup resources with the operator restore procedure.
Status: current. Reviewed against: `6b7d5bf2` and this revision.

## Velero, Kopia and B2

[Velero](../apps/backup-system/velero.md) takes CSI snapshots of application volumes and moves their contents with Kopia. Macs and Windows machines use Kopia directly for Documents. Both write to the same local S3 bucket. Velero manages repositories by namespace under `velero/`. The workstations share one repository under `workstations/`. The [backup store](../apps/backup-system/backup-store.md) publishes a checked ZFS snapshot of those two prefixes to B2 each night. A single dedicated B2 key serves replication and recovery. Hourly ZFS snapshots remain available for short local recovery. Shared media and Samba data need their own recovery source.

The [backup checks](../apps/backup-system/backup-checks.md) compare completed uploads with eligible claims, check the enrolled workstation sources and maintain the workstation repository. Follow the [Velero and Kopia runbook](../operations/velero-recovery.md) for an application restore, a control-plane rebuild or loss of the pool. Cut over after the expected Velero uploads complete, each active workstation has a checked Kopia snapshot, and the same recovery points are available from the independently checked B2 replica.

## Workstation and scheduler handoff

For each active workstation, compare the effective Documents path and exclusions, confirm the new scheduler ran under its intended identity, and verify a known file from the new snapshot. After acceptance, disable that machine's former Restic task (`com.restic.backup` on macOS and `ResticBackup` on Windows). Remove retired machines from the expected-source roster. A Windows client that remains active needs an observed Task Scheduler run on that machine.

Before applying the cleanup revision, inventory active writers including dormant clients and any ad hoc Jobs. Pause Argo reconciliation for the cutover, suspend the retiring cluster schedules and drain their running Jobs. Verify the dedicated B2 bucket keeps previous versions for 30 days, has no expiration of current files, and contains a checked receipt recoverable with the bucket key. After releasing Argo, check the new backup schedules, alert evaluation, latest complete Velero uploads, active workstation snapshot IDs and external B2 receipt. The [mirror runbook](../apps/backup-system/backup-store.md) covers interrupted transfers and re-enrollment of a replacement dataset.

Cluster recovery needs human access to the Talos identity at `op://Homelab/talos_secrets_yaml/value` and the ESO bootstrap token at `op://Personal/_home-ops-eso/token`. Follow the [operator recovery procedure](../operations/secrets-maintenance.md#recover-an-operator-machine) on a replacement machine.

## Sources

- [Talos identity](../../../ansible/roles/cli_secrets/files/talos.env) and [platform token](../../../ansible/roles/cli_secrets/files/platform.env)
- [Velero, object storage and coverage checks](../../../apps/backup-system)
- [Handoff checks](../../../ansible/roles/platform/tasks/verify_storage.yml)
- [Operator tasks](../../../Taskfile.yaml)

## Related pages

- [Storage](storage.md)
- [Talos bootstrap](talos-bootstrap.md)
