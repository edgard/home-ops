# Control-plane backup

Purpose: recover the single-node Kubernetes control plane with its original volume bindings.
Status: current. Reviewed against: `dae123f8` and this revision.

The daily CronJob brackets a Talos etcd snapshot with two inventory reads.
It compares Kubernetes node and storage identities with the native ZFS
inventory served by the [storage maintenance workload](../kube-system/storage-maintenance.md).
The second observation must postdate the snapshot. Each bound claim must match
its PV reference, and each mapped dataset must have a native GUID.

The snapshot container receives a Talos credential limited to `os:etcd:backup`.
Only the inventory containers mount a Kubernetes API token. The Job validates
the snapshot's embedded SHA-256 and packages the snapshot and inventory in
memory. The upstream SOPS container encrypts the archive using the operator's public age recipient.
Only the encrypted archive reaches the Restic container, which verifies the
repository ID before writing the `control-plane` snapshot family. Existing
Restic maintenance mirrors these snapshots to B2. Grafana monitors the
CronJob's last success.

Store the corresponding age identity and Talos bootstrap identity off the
cluster. A recovery operator needs both the Restic password and the matching
age identity to read the archive. The [Talos recovery procedure](../../architecture/talos-bootstrap.md#recover-the-existing-control-plane)
describes the volume checks before workloads are released.

## Sources

- [Application](../../../../apps/platform-system/control-plane-backup/app.yaml)
- [CronJob, public recipient and volume boundaries](../../../../apps/platform-system/control-plane-backup/values.yaml)
- [Inventory and snapshot verification](../../../../apps/platform-system/control-plane-backup/manifests/control-plane-backup.configmap.yaml)
- [Talos snapshot credential](../../../../apps/platform-system/control-plane-backup/manifests/control-plane-backup.talos-serviceaccount.yaml)

## Related pages

- [Backup and recovery](../../architecture/backup-recovery.md)
- [Restic runbook](../../operations/restic-backup-restore.md)
