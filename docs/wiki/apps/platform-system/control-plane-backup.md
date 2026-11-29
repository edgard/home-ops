# Control-plane backup

Purpose: recover the single-node Kubernetes control plane with its original volume bindings.
Status: current. Reviewed against: `8ffc9645` and this revision.

The daily CronJob brackets a Talos etcd snapshot with two inventory reads.
It compares Kubernetes node and storage identities with the native ZFS
inventory served by the [storage maintenance workload](../kube-system/storage-maintenance.md).
The second observation must postdate the snapshot. Each bound claim must match
its PV reference, and each mapped dataset must have a native GUID.

The snapshot container receives a Talos credential limited to `os:etcd:backup`.
Only the inventory containers mount a Kubernetes API token. The Job validates
the snapshot's embedded SHA-256 and records a checksum of the complete file
in the inventory. Restic reads the two files from a read-only memory-backed
mount, verifies the repository ID and backs them up together under the
`control-plane` tag. The existing maintenance job mirrors the encrypted
Restic repository to B2. Grafana monitors the CronJob's last success.

Anyone who can read and unlock the shared Restic repository can recover the
raw etcd database and its volume inventory. Retain
the repository recovery credentials and matching Talos identity off-node.
The [Talos recovery procedure](../../architecture/talos-bootstrap.md#recover-the-existing-control-plane)
covers file verification and the volume checks before workloads are released.

## Sources

- [Application](../../../../apps/platform-system/control-plane-backup/app.yaml)
- [CronJob, Restic upload and volume mounts](../../../../apps/platform-system/control-plane-backup/values.yaml)
- [Inventory and snapshot verification](../../../../apps/platform-system/control-plane-backup/manifests/control-plane-backup.configmap.yaml)
- [Talos snapshot credential](../../../../apps/platform-system/control-plane-backup/manifests/control-plane-backup.talos-serviceaccount.yaml)

## Related pages

- [Backup and recovery](../../architecture/backup-recovery.md)
- [Restic runbook](../../operations/restic-backup-restore.md)
