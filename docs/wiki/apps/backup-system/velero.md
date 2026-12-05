# Velero

Purpose: Protect application PVCs and restore them independently of the original Kubernetes control plane.
Status: current. Reviewed against: `321e03e2` and this revision.

## Data and recovery

Velero selects claims in the four application namespaces. A volume policy takes an OpenEBS CSI snapshot of each bound `zfs-appdata` claim and streams its filesystem into the namespace’s Kopia repository. The snapshot captures a crash-consistent point for one volume. The schedules share one backup template and alternate daily and monthly retention. The catalog and repository objects live together in the `velero/` prefix of the local store. Replication copies those objects to B2. Application manifests and secrets come from Git and 1Password. [Schedules and storage location](../../../../apps/backup-system/velero/values.yaml) · [Volume policy](../../../../apps/backup-system/velero/manifests/velero-appdata-policy.configmap.yaml)

## Dependencies and operations

The server and node agent share the release image. Argo CD installs the matching release CRDs separately from the chart. The node agent runs one transfer at a time and can restore before application pods start. ESO supplies the S3 credentials and repository password. Preserve the original repository password in 1Password for recovery. [Release sources](../../../../apps/backup-system/velero/app.yaml) · [Node agent](../../../../apps/backup-system/velero/manifests/velero-node-agent.configmap.yaml) · [Repository password](../../../../apps/backup-system/velero/manifests/velero-repo-credentials.externalsecret.yaml)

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
