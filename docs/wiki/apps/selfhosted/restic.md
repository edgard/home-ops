# Restic

Purpose: Restic serves the shared backup repository and runs appdata backup and maintenance jobs.
Status: current. Reviewed against: `dae123f8` and this revision.

## Dependencies

The server requires the prebound `restic-repo` volume, a pool identity
verified for this boot, the repository authentication file and the expected
repository ID. Multus provides the workstation-facing LAN address. Namespace
backup Jobs mount their own claims. Home automation obtains the two Restic
credential fields through a Kubernetes SecretStore restricted to the existing
Restic Secret in selfhosted.

## Data and recovery

The server exposes the `dpool/restic` filesystem and checks its
identity before opening it. The selfhosted backup reads named appdata PVCs.
The daily encrypted B2 copy checks the local repository identity and looks up
the approved snapshot on the destination using object metadata. It uploads new packs and indexes,
refreshes the repository authentication file, then publishes new snapshots.
See the [runbook](../../operations/restic-backup-restore.md) for enabling
the copy and recovering files.

## Networking and monitoring

The ClusterIP Service supports in-cluster clients. The Multus attachment and
DNS endpoint give workstation clients a stable repository URL.
The pre-handoff server is cluster-only and read-only. Check namespace Job
exit status, daily offsite copy status and the weekly local integrity result.
Grafana alerts on overdue backup jobs and the separate weekly integrity
timestamp that the maintenance job publishes to Node Exporter.

## Sources

- [App metadata](../../../../apps/selfhosted/restic/app.yaml)
- [Helm values](../../../../apps/selfhosted/restic/values.yaml)
- [Raw manifests](../../../../apps/selfhosted/restic/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Restic restore transaction](../../decisions/restic-restore-transaction.md)
- [Backup and recovery](../../architecture/backup-recovery.md)
- [Restic runbook](../../operations/restic-backup-restore.md)
