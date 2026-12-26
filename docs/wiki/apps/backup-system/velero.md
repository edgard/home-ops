# Velero

Purpose: Protect application PVCs and restore them independently of the original Kubernetes control plane.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Data and recovery

Velero selects claims in the four application namespaces. A volume policy takes an OpenEBS CSI snapshot of each bound `zfs-appdata` claim and streams its filesystem into the namespace’s Kopia repository. The snapshot captures a crash-consistent point for one volume. The schedules share one backup template and alternate daily and monthly retention. The catalog and repository objects live together in the `velero/` prefix of the local store. Replication copies those objects to B2. Application manifests and secrets come from Git and 1Password. [Schedules and storage location](../../../../apps/backup-system/velero/values.yaml) · [Volume policy](../../../../apps/backup-system/velero/manifests/velero-appdata-policy.configmap.jsonnet)

## Enroll an application namespace

Keep `workstations` outside both CSI schedules. The two retained local
volumes use [explicit disk admission](../workstations/hermes.md#admit-the-disks).
Selected SSD contents have a separate [capture job](backup-checks.md#hermes-ssd-export).

Before adding its first appdata claim, record the UTC effective time and first
scheduled backup that must cover the namespace. Include it in both
[schedules](../../../../apps/backup-system/velero/values.yaml), the
[coverage checker](../../../../apps/backup-system/backup-checks/manifests/backup-checks.configmap.jsonnet),
the [recovery writer fence](../../../../ansible/roles/platform/defaults/main.yml),
and the [mirror identity](../../../../apps/backup-system/backup-store/manifests/backup-store-scripts.configmap.jsonnet).
At expansion, update the checker to apply the new namespace only to backups
from its enrollment onward. Verify a retained pre-enrollment backup still
passes and that the first eligible backup has one completed DataUpload with
the original PVC UID and a Kopia snapshot ID for each bound appdata claim.

Suspend the scheduled mirror and let any running mirror finish before the
enrollment change. Compare the existing approved descriptors and the new Kopia
descriptor with the verified repositories. A changed identity requires the
source and current B2 replica to match before the next automatic transfer.
Reconcile new objects under operator control, verify equality, and approve
the expanded identity independently in B2. Resume the mirror, compare its
new receipt with that approval and retain the prior generation for recovery.
See the [mirror and re-enrollment procedure](backup-store.md).

## Dependencies and operations

The server and node agent share the release image. Argo CD installs the matching release CRDs separately from the chart. The node agent runs one transfer at a time and can restore before application pods start. ESO supplies the S3 credentials and repository password. Preserve the original repository password in 1Password for recovery. [Release sources](../../../../apps/backup-system/velero/app.yaml) · [Node agent](../../../../apps/backup-system/velero/manifests/velero-node-agent.configmap.jsonnet) · [Repository password](../../../../apps/backup-system/velero/manifests/velero-repo-credentials.externalsecret.yaml)

The server reaches the backup store over cluster DNS. LAN clients download signed backup and restore artifacts through the private HTTPS endpoint. The chart exposes Velero’s `/metrics` on its ClusterIP Service. Check expected uploads by claim and the last verified B2 mirror independently. [Local object store and mirror](../../../../apps/backup-system/backup-store/values.yaml)

## Sources

- [Helm deployment](../../../../apps/backup-system/velero/values.yaml)
- [Recovery overrides](../../../../apps/backup-system/velero/recovery-values.yaml)
- [Temporary OpenEBS snapshot class](../../../../apps/backup-system/velero/manifests/velero-zfs.volumesnapshotclass.yaml)
- [Velero CSI data movement](https://velero.io/docs/v1.19/csi-snapshot-data-movement/) describes snapshot uploads and restores.

## Related pages

- [Backup store](backup-store.md)
- [Restore application PVCs](../../operations/velero-recovery.md)
- [Backup and recovery](../../architecture/backup-recovery.md)
- [OpenEBS ZFS LocalPV](../kube-system/zfs-localpv.md)
