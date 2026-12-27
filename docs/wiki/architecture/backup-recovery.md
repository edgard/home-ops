# Backup and recovery

Purpose: connect deployed backup resources with the operator restore procedure.
Status: current. Reviewed against: `f0700333` and this revision.

## Velero, Kopia and B2

[Velero](../apps/backup-system/velero.md) takes CSI snapshots of application volumes and moves their contents with Kopia. Macs and Windows machines use Kopia directly for Documents. Both write to the same local S3 bucket. Velero manages repositories by namespace under `velero/`. The workstations share one repository under `workstations/`. The [backup store](../apps/backup-system/backup-store.md) publishes a checked ZFS snapshot of those two prefixes to B2 each night. A single dedicated B2 key serves replication and recovery. Hourly ZFS snapshots remain available for short local recovery. Shared media and Samba data need their own recovery source.

The [backup checks](../apps/backup-system/backup-checks.md) compare completed uploads with eligible claims, check the enrolled workstation sources and maintain the workstation repository. Follow the [Velero and Kopia runbook](../operations/velero-recovery.md) for an application restore, a control-plane rebuild or loss of the pool.

## Workstation enrollment

[Hermes](../apps/backup-system/backup-checks.md#hermes-ssd-export) has
a separate daily capture job. It uses the same workstation repository
and mirror but has no entry in the shared Documents roster. Only selected
guest state and documents are eligible. Neither virtual disk nor the
projects tree has an image backup. Measure freshness from the verified
source time after boot. Preserve the local proof and approved mirror
enrollment separately. Require a [receipt-pinned restore](../apps/backup-system/backup-checks.md#confirm-the-offsite-generation)
with a fresh cache before claiming offsite recovery.

Install the Documents backup on each workstation and add its exact Kopia source
identity to the private roster. On macOS, grant the installed Kopia executable
Full Disk Access so the root launch daemon can read Documents. The Windows installer starts the first backup
and schedules the daily task as SYSTEM. Verify the source path, exclusions, scheduler
exit status and a known file restored from the first snapshot. Update the roster
when a source moves or a machine retires. [Workstation installers](https://github.com/edgard/dotfiles#standalone-backups) · [Coverage and enrollment](../apps/backup-system/backup-checks.md#workstation-enrollment-and-maintenance)

## Recovery access

Use the mirror receipt to select a checked offsite generation. The required B2 lifecycle keeps current files and retains hidden and superseded versions for 30 days. Confirm the effective lifecycle in the B2 console before selecting an older recovery point. The [mirror runbook](../apps/backup-system/backup-store.md) covers
interrupted transfers and replacement datasets.

Cluster recovery needs human access to the Talos identity at `op://Homelab/talos_secrets_yaml/value` and the ESO bootstrap token at `op://Personal/_home-ops-eso/token`. Follow the [operator recovery procedure](../operations/secrets-maintenance.md#recover-an-operator-machine) on a replacement machine.

## Sources

- [Talos identity](../../../ansible/roles/cli_secrets/files/talos.env) and [platform token](../../../ansible/roles/cli_secrets/files/platform.env)
- [Velero, object storage and coverage checks](../../../apps/backup-system)
- [Handoff checks](../../../ansible/roles/platform/tasks/verify_storage.yml)
- [Operator tasks](../../../Taskfile.yaml)

## Related pages

- [Storage](storage.md)
- [Talos bootstrap](talos-bootstrap.md)
