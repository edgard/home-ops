# Storage and shared media

Purpose: explain appdata provisioning and the two shared filesystem mounts.
Status: current. Reviewed against: `1e93e73c` and this revision.

OpenEBS provisions a ZFS filesystem under `dpool/k8s` when a Pod first
consumes a managed claim. The default class retains the dataset after PVC
deletion. Preserve the PV handle and claim UID to identify an existing copy.
A replacement PVC receives a new UID. A restored PVC can bind a PV provisioned for a temporary restore claim. Resolve `spec.volumeName`, verify the PV claim reference, and follow its CSI `volumeHandle` to the OpenEBS volume and native dataset. The single-node pool provides local
storage for Pods scheduled to this node.

Media applications share the prebound `media/media` claim. The object gateway uses the retained `backup-system/backup-store` claim. Both use local volumes with hostname affinity. Verify the mounted ZFS datasets and this boot's physical pool identity before releasing writers. Set the media root to GID 0 and mode 2770. Foundation checks the group and the required permission bits. Inspect the full mode to detect extra permissions. Downloads and the media library share the filesystem for hardlinks. Jellyfin consumes the media library read-only.

Keep the Talos identity, physical enrollment records and B2 credentials outside the cluster. On a rebuilt control plane, use [Velero recovery](../operations/velero-recovery.md) and verify each restored claim's actual CSI handle and native ZFS dataset before application handoff.
The [Samba service](../apps/selfhosted/samba.md) mounts the media and dump
filesystems directly from its own namespace. Its startup checks the pool marker
and each ZFS mount before allowing LAN guests to write. These shared datasets
need independent backups.

If [binding verification](../../../ansible/roles/platform/filter_plugins/storage.py)
reports missing PVCs, keep the selected mode and stop. Check each namespace
and claim against the chart, retained PVs, CSI volumes, native datasets and
restore evidence before creating anything or retrying. Never switch to an
empty site to bypass a missing claim. Only explicitly authorized empty-site
preparation may return absent appdata claims for creation. The media claim
is mandatory. Check the backup store binding whenever its claim exists.

## Workstation disks

The [claim inventory](../../../ansible/roles/platform/files/claims.py) reserves
two static claims in `workstations`. The system image lives on the Talos
SSD under `/var/mnt/hermes/root`. The projects image lives in a separate
ZFS filesystem under `/var/mnt/dpool/hermes-projects/volume`. Each has a
same-named retained local volume pinned to the current claim UID and node.
The [binding checks](../../../ansible/roles/platform/filter_plugins/storage.py)
allow absent or waiting claims and reject unexpected bindings.

Neither disk participates in OpenEBS appdata creation or Velero schedules.
Keep recoverable documents on the system disk and verify a guest export
before relying on recovery. Re-clone projects after loss. Any local-only
changes on the projects disk can be lost.

## Local telemetry

Grafana and VictoriaMetrics use the default `zfs-appdata` class with the other
managed applications. Hourly recursive snapshots cover both databases. Velero moves both claims through CSI snapshots to the [backup store](../apps/backup-system/backup-store.md). Size the metrics claim
against observed growth and allow additional pool space for overwritten blocks
held by local snapshots.

## Prepare storage for a Talos install

Bootstrap expects a prepared pool named `dpool` with four identified data
partitions on separate HDDs, and a separate Talos system SSD. Keep the pool
GUID and each member's GPT PARTUUID in the private site inventory. The Talos
role checks them before enabling automatic import. On a replacement control
plane, reuse the existing filesystems, repository and credentials.

| ZFS filesystem | Mountpoint | Used by |
| --- | --- | --- |
| `dpool` | `/var/mnt/dpool` | Talos host |
| `dpool/k8s` | `none` | OpenEBS creates each claim's filesystem below this parent |
| `dpool/dump` | `/var/mnt/dpool/dump` | File services on the LAN |
| `dpool/media` | `/var/mnt/dpool/media` | Prebound shared media PV |
| `dpool/backups` | `/var/mnt/dpool/backups` | Retained [VersityGW backup store](../apps/backup-system/backup-store.md) |

When preparing `dpool/backups` from the privileged storage-health pod, `chroot /host` retains the pod's mount namespace. Mount an existing dataset in the host PID 1 mount namespace:

```sh
nsenter --mount=/host/proc/1/ns/mnt --root=/host/proc/1/root -- /usr/local/sbin/zfs mount dpool/backups
```

Check the host and kubelet mountinfo for filesystem type `zfs`, source `dpool/backups`, and mount root `/` at `/var/mnt/dpool/backups`. Create the dataset only when preparing intentionally new storage. If a failed gateway pod bound the parent dataset before the correct mount appeared, recreate that pod after verifying both mount views.

Foundation verifies the media and repository mounts. Samba verifies its two
exported mounts when the pod starts.

For a site built on empty disks, prepare this layout on the verified storage
host. Use POSIX ACLs and extended attributes on the OpenEBS parent
(`acltype=posixacl`, `xattr=sa`). The host-mounted filesystems use
`canmount=on`. Disable ZFS NFS and SMB sharing. Inspect the effective
properties with `zfs list -r -o name,canmount,mountpoint,sharenfs,sharesmb dpool`
and record the GUID with `zpool get -Hp -o value guid dpool` before exporting
the pool for Talos. [OpenZFS dataset creation](https://openzfs.github.io/openzfs-docs/man/master/8/zfs-create.8.html)

On an empty site, prepare `dpool/backups` and follow the [backup-store enrollment procedure](../apps/backup-system/backup-store.md). On a replacement pool, first rehydrate the checked B2 view and compare its contents.

## Sources

- [StorageClass and shared media binding](../../../apps/kube-system/zfs-localpv/manifests)
- [CSI node guard](../../../apps/kube-system/zfs-localpv/values.yaml)
- [Backup-store storage manifests](../../../apps/backup-system/backup-store/manifests)
- [Storage verification and bootstrap](../../../ansible/roles/platform/tasks)
- [Shared-media validation](../../../validation/data.py)

## Related pages

- [Backup and recovery](backup-recovery.md)
- [Shared media ownership](../decisions/shared-media-group.md)
- [Storage maintenance](../apps/kube-system/storage-maintenance.md)

Before first handoff, the recovery check rejects writable mounts of the pool,
its descendants and parents such as `/var/mnt` or `/`. A literal subpath
narrows the check. Dynamic subpaths cannot establish isolation. A read-only bind can
leave nested mounts writable. The [recovery check](../../../ansible/roles/platform/filter_plugins/storage.py)
requires recursive read-only mode set to `Enabled` for overlapping mounts.
The bootstrap ZFS node driver and its controlled Pods need their specific
propagated `/host` mount for CSI. Verify that trusted driver and independently
stop privileged writers before recovery.

Recovery includes explicit namespaced PVC manifests and renders only
app-template charts declaring managed persistence. Validation compares that
selection with the full render and verifies both Velero schedules. Declare
new storage as standalone PVCs. Implicit StatefulSet claim templates cannot
be admitted by this recovery path.
