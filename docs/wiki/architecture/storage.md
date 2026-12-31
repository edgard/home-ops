# Storage and shared media

Purpose: explain appdata provisioning and the two shared filesystem mounts.
Status: current. Reviewed against: `850e745e` and this revision.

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

## Appdata expansion

The [thin-provisioned class](../../../apps/kube-system/zfs-localpv/manifests/zfs-localpv-appdata.storageclass.yaml)
allows expansion without reserving pool space. [Recursive snapshots](../apps/kube-system/storage-maintenance.md)
retain changed blocks against the dataset quota. Check pool and parent
headroom, snapshot usage, quota and mounted free space before and after
increasing the existing PVC request through GitOps. Verify the same binding
and dataset. If expansion stalls, keep the larger request and investigate
CSI and ZFS. Never shrink or replace the claim or prune recovery points.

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

### Hold workstation writers

Before [disk admission](../apps/workstations/hermes.md#admit-the-disks),
keep Hermes `Halted` at the synced revision and drain launchers. Hold this
state through layout, preparation and binding. The [disk client](../../../ansible/roles/platform/files/hermes.py)
checks Pods and standard controllers across namespaces, including init and
ephemeral containers, suspended CronJobs and scaled-down ReplicaSets. A
literal subpath can narrow access. Treat dynamic subpaths as exposing their
whole source. Read-only `/` with `HostToContainer` still exposes writable
nested filesystems. The bootstrap CSI exception below applies only to cold
platform handoff.

**Preview the hold.** The pinned [OpenEBS chart](../../../apps/kube-system/zfs-localpv/app.yaml)
generates the plugin's `/host` separately from [verify-storage](../../../apps/kube-system/zfs-localpv/values.yaml).
The [app-template chart](../../../apps/platform-system/node-exporter/app.yaml)
doesn't pass `recursiveReadOnly` through persistence mounts. Preview the
rendered controllers directly. Expect nine replacements across seven objects,
including [maintenance](../../../apps/kube-system/storage-maintenance/values.yaml),
[node-exporter](../../../apps/platform-system/node-exporter/values.yaml) and
[mirror freeze and release](../../../apps/backup-system/backup-store/values.yaml).
Keep `readOnly: true`, drop propagation and require `recursiveReadOnly: Enabled`
only on these root mounts. Leave the transfer container unchanged. Keep the
gateway, Velero and unrelated schedules running.

In Bash export the verified `KUBE_CONTEXT` used by the playbook. Compare
live templates with the synced chart renders and save originals and UIDs
privately outside the checkout. This prints JSON Patch and checks the server
preview only. Require seven `true` results and no errors. Stop on drift.

```bash
preview_hold() (
  set -eo pipefail
  k=(kubectl --context "${KUBE_CONTEXT:?}" -n "$1")
  patch=$("${k[@]}" get "$2" -o json | jq -ce --arg want "$3" '
    (if .kind == "CronJob" then path(.spec.jobTemplate.spec.template.spec)
     else path(.spec.template.spec) end) as $base |
    getpath($base) as $pod |
    ((if .metadata.name == "node-exporter" then {name:"root",mountPath:"/host/root"}
     else {name:"host-root",mountPath:"/host"} end) + {readOnly:true}) as $m |
    ($m + {mountPropagation:"HostToContainer"}) as $old |
    ($m + {recursiveReadOnly:"Enabled"}) as $new |
    select([$pod.volumes[] | select(.hostPath.path == "/").name] == [$m.name]) |
    [($pod | path((.initContainers[]?,.containers[]).volumeMounts[]?)) as $p |
      select($pod | getpath($p).name == $m.name) |
      {who:($p[0]+"/"+($pod|getpath($p[:2]).name)), p:($base+$p)}] as $hits |
    select(([$hits[].who]|sort) == ($want|split(" ")|sort)) |
    [{op:"test",path:"/metadata/uid",value:.metadata.uid},
     {op:"test",path:"/metadata/resourceVersion",value:.metadata.resourceVersion},
     ($hits[].p | ("/"+join("/")) as $path |
      {op:"test",path:$path,value:$old}, {op:"replace",path:$path,value:$new})]') || exit 1
  printf '%s %s %s\n' "$1" "$2" "$patch"
  "${k[@]}" patch "$2" --type=json -p "$patch" --dry-run=server -o json |
    jq -e --argjson p "$patch" '
      [.. | objects | select(.mountPath == $p[-1].value.mountPath)] ==
      [$p[] | select(.op == "replace").value]'
)
preview_hold kube-system ds/zfs-localpv-node 'initContainers/verify-storage containers/openebs-zfs-plugin'
preview_hold kube-system deploy/storage-maintenance-health containers/check
for job in snapshot scrub smart; do
  preview_hold kube-system "cronjob/storage-maintenance-$job" containers/app
done
preview_hold platform-system ds/node-exporter containers/app
preview_hold backup-system cronjob/backup-store-mirror 'initContainers/freeze containers/app'
```

**Rehearse both directions on a disposable node first.** Admission cannot
prove runtime support. Check effective recursive read-only in container
status and `ro` on the root bind and every nested mount in the container's
mountinfo. Exercise init and scheduled containers too. Check privileged
host and ZFS access separately. Losing propagation can hide new mounts.
The single-node CSI rollout replaces the driver Pod. Keep `pods-mount-dir`
bidirectional and preserve the registrar, sockets, devices and boot check.
Require working chroot ZFS commands, current boot marker, CSI registration,
existing volumes and a disposable publish/unpublish after each CSI rollout.
If CSI needs the old mount or a restart would disrupt backups, defer disk work.

**Apply within a bounded window.** Use a reviewed temporary PR for deny sync
windows in the [owning projects](../../../argocd/projects), matching only
`zfs-localpv`, `storage-maintenance`, `node-exporter` and `backup-store`.
Verify sync is blocked and idle despite [self-heal](../../../argocd/appsets/apps.appset.yaml).
Freeze merges, upgrades and manual starts. Set a rollback deadline before
the windows expire or the next affected run. Let existing maintenance and
mirror Jobs finish, including manual runs.
Between CSI operations, apply one freshly reviewed patch at a time with
`kubectl --context "$KUBE_CONTEXT" -n "$ns" patch "$target" --type=json -p "$patch"`
using the printed namespace, target and JSON. Match the saved UID and
re-preview on conflict. Never replay a stale patch.
Wait for each rollout and repeat runtime checks. If a non-CSI consumer
cannot run safely, withdraw only that controller and its Pods between runs
or use a verified disjoint source. Defer if any backup would be missed.

Wait for old Pods to disappear. Verify ownership, zero replicas and no Pods
before removing only obsolete conflicting health ReplicaSets. Inspect live
templates and replacement Pods again after reconciliation. From the repository
root require this read-only scan to succeed before each disk operation, with
no helper running. Resolve every reported writer and rerun until clear.

```sh
HERMES_NAMESPACE=workstations PYTHONPATH=ansible/roles/platform/files \
  .venv/bin/python -B -c 'import hermes; hermes.usage()'
```

Maintain the hold through bind. On failure stop disk work and keep Hermes
halted. Once helpers are gone, reverse only applied changes on the saved
UIDs. Swap `$old` and `$new` in the two patch operations and preview again
with fresh resource versions. Restore withdrawn controllers from the saved
revision. Compare templates, remove the deny windows by PR and verify sync,
CSI, storage health, telemetry and backup continuity before guest release.

### Verify and publish images

The [layout check](../../../ansible/roles/platform/templates/hermes-layout.yml.j2)
checks host and kubelet views before changing Talos or creating ZFS storage.
A new projects mountpoint must be absent in both views, including dangling
links. Stop on stacked or nested mounts. The [disk helper](../../../ansible/roles/platform/files/hermes-disk.sh)
keeps new images private as `disk.partial`. It checks GPT partition 1 bounds
and runs `e2fsck -fn` on both ext4 filesystems without mounting them.
The [publication tasks](../../../ansible/roles/platform/tasks/hermes_publish.yml)
recheck the lock, boot, mounts, claims, bindings and writers before each
no-replace publication and again at bind. Save the UUIDs off-node.

### Recover interrupted disk preparation

The [helper](../../../ansible/roles/platform/files/hermes-disk.sh) keeps
verification stamps in its own `/tmp`. Once it is gone, a UUID selects
only `disk.img`. Never adopt a partial, rename or link it to `disk.img`,
or replay publication by hand.

Keep the full [writer hold](#hold-workstation-writers) and launcher guards.
Require synced `Halted`, no pending start, VMI, launcher or upgrade.
Confirm the old run ended and its disk helper and observers are gone by UID.
Acquire the [storage lock](../operations/velero-recovery.md#coordinate-cold-storage-operations)
for manual work. Recheck its UID and the writer scan before any change.
Verify unchanged boot, SSD identity, pool and dataset GUIDs,
[host and kubelet mount views](../../../ansible/roles/platform/files/hermes-mounts.sh),
VM and claim UIDs, PV UIDs and claim references, and any identity map
against the run records.

Inspect each child and all entries without following links. Check both
`disk.partial` and `disk.img`, recording types, owners, modes, sizes,
devices, inodes and link counts. Stop on drift, symlinks, unexpected
entries or uncertainty. Preserve surviving and uncertain copies in place.
Never repair the sole surviving copy. Classify both disks before moving
anything and stop if either state is unexplained.

- **Complete publication.** Require only a regular `disk.img` with one
  link, expected size, directory and file owned by 107:107 and verified
  recorded UUID. Keep that UUID even if the other disk needs preparation.
- **Interrupted publication.** The helper links the image, unlinks the
  partial, then changes directory ownership. Both names on one inode
  with two links, or a lone image still in a root-owned directory,
  mean stop for offline investigation. Preserve every name. Do not
  unlink, change ownership or retry an incomplete publication.
- **Unpublished staging only.** Require proof this run created the
  private root-owned `0700` child for a brand-new, never-bound disk.
  Require the same pending claim, no PV or conflicting identity, no
  `disk.img` entry and only a regular single-link `disk.partial` or an
  empty child. A pending claim alone cannot prove this history.
  Under the same hold and lock, recheck both mount views, the directory
  inode and contents immediately before the move.
  Quarantine the **entire child** by atomic same-filesystem rename to a
  fresh private sibling outside all disk targets using
  `renameat2(RENAME_NOREPLACE)`. Stop if unavailable or on conflict.
  Never move the parent mount, overwrite or discard the quarantine.
  Verify its inode and record its location.

Require each fresh target's child path to be absent in both views, including
dangling links. Release only your lock UID and maintain the writer hold
while [disk admission](../apps/workstations/hermes.md#admit-the-disks)
takes its own lock. Run fresh `prepare` with the recorded dataset GUID
and `new` only for proven absent new targets. Pass the recorded UUID for
any complete image in the same run. Save fresh UUIDs off-node.
If both publications completed, skip preparation. Bind only with both
verified UUIDs after any required retained-system quarantine.

### Quarantine a retained system

Ordinary first bind compares the complete raw system disk against the
pinned Debian conversion with the recorded GPT UUID. A changed system
requires **offline rescue before bind**, including after projects loss.
Apply the [recovery holds](../operations/velero-recovery.md#rescue-a-retained-hermes-os)
and [writer hold](#hold-workstation-writers). In Git keep `Halted`, remove
networks and interfaces and set `domain.devices.autoattachPodInterface: false`,
`autoattachSerialConsole: true` and `logSerialConsole: false` under the same
devices block. Verify sync, no pending start, VMI or launcher and exclusive
operator access to the console and storage.

**Install the independent guard before disk work.** On the verified context
create the [rescue policy and binding](../../../ansible/roles/platform/files/hermes-rescue.yaml)
with `kubectl create -f ansible/roles/platform/files/hermes-rescue.yaml`.
Keep both outside Argo CD so even a revert to networked `Always` cannot
launch Hermes. Record both UIDs and stop on conflicts or partial installation.
Verify both specs, current observed policy generation, empty type-check
results and no conditions. With no VMI present, test admission on the same
cluster before bind and again before starting. Use the halted VM template
without labels. Run each probe separately.

```sh
vmi=$(kubectl -n workstations get vm hermes -o json | jq -ce '{
  apiVersion:"kubevirt.io/v1", kind:"VirtualMachineInstance",
  metadata:{name:"hermes",namespace:"workstations"}, spec:.spec.template.spec}')
printf '%s\n' "$vmi" | kubectl create --dry-run=server -f -
printf '%s\n' "$vmi" | jq '
  del(.spec.domain.devices.autoattachPodInterface) |
  .spec.domain.devices.interfaces = [{name:"default",masquerade:{}}] |
  .spec.networks = [{name:"default",pod:{}}]' | kubectl create --dry-run=server -f -
```

Require disconnected success and networked denial by `hermes-rescue` with
`Hermes rescue requires a disconnected VMI.` Any other outcome stops recovery.
The [bind client](../../../ansible/roles/platform/files/hermes.py) checks both
live specs against the committed file and verifies policy status on every
rescue recheck. Restrict changes throughout the hold. After interruptions
recheck UIDs and repeat both probes before resuming.

**Prove console access and rollback first.** [Hermes is password locked](../../../ansible/roles/hermes_guest/tasks/main.yml).
SSH keys cannot log in on ttyS0. Rehearse the following offline edits, a
disconnected `virtctl -n hermes-smoke console hermes` login, `sudo id -u`
returning zero with all masks in place, shutdown, cleanup and restore from
a verified copy on [disposable disks](../operations/hermes-launch.md#rehearse-on-disposable-disks).
For projects-only loss with the root PV bound, use a separate matched
disposable cluster or current evidence of this full rehearsal on a matching
setup. Same-cluster `hermes-smoke` is blocked. Never unbind a surviving PV.
Use a provisioned Debian fixture matching the guest's account, PAM, sudo and
console settings without production data. Also prove you can halt externally,
detach and recover offline if login fails. Without both paths stay halted.

Preserve the original and a verified rollback copy. Work only on a copy
in a trusted isolated rescue environment under the [storage lock](../operations/velero-recovery.md#coordinate-cold-storage-operations).
Never start the retained OS to install masks. Record original files, links,
ownership, modes and enablement privately, including account databases and
their backups.

1. Inspect the guest account, linger settings, enabled units, schedules,
   alternate unit paths, container restart policies and network agents.
   Resolve any unexpected automation before continuing. Use the exact
   [quarantine list](../../../ansible/roles/platform/files/hermes-disk.sh)
   in `quarantine()`. Move local unit files aside privately first. Create
   direct links to `/dev/null` under the offline root in
   `/etc/systemd/system` and `/home/hermes/.config/systemd/user` as listed.
   Include the actual Hermes UID in the user manager instance mask. Global
   user masks alone can be overridden. Resolve higher-priority
   `system.control` and `user.control` paths. Check the links independently.
2. Verify `ROOT` is the offline copy's mounted root, `rescueops` and its
   home are absent, the sudo group grants administration and SSH requires keys.
   Run `systemctl --root="$ROOT" enable serial-getty@ttyS0.service`. Create a
   temporary operator with `useradd -R "$ROOT" -m -G sudo -s /bin/bash rescueops`.
   Set a unique temporary password only at the private, unrecorded, no-echo
   prompt of `passwd -R "$ROOT" rescueops`. Keep credentials out of arguments,
   files, logs, manifests and Git. Require `P` from `passwd -R "$ROOT" -S rescueops`
   and check getty enablement, PAM and sudo rules offline. Keep Hermes locked.
3. Cleanly detach, verify the disk identities and location, remove helpers
   and release only your lock. Add `-e hermes_rescue=true` to the usual
   **bind** command with both UUIDs. The helper reads masks directly from
   ext4. Keep both guards. Sync only the change to `Manual`, verify the
   disconnected template and start once. Verify the VMI has no NIC and the
   launcher has no `guest-console-log` before using `virtctl -n workstations console hermes`.
   Require login and sudo as rehearsed. Verify loopback only, inactive
   automation, disk identities, projects mount and SSH fingerprints per
   [isolated inspection](../operations/velero-recovery.md#rescue-a-retained-hermes-os).
4. Power off, sync disconnected `Halted` and verify no VMI, launcher or
   pending start. Under the lock reverse the temporary account and getty
   changes offline. Restore the saved account files and backups after
   checking for unrelated changes. Remove only the new home and verify
   no rescue access remains. Keep automation masked. Detach and release
   the lock. Confirm the trusted SSH recovery key and host fingerprint.

**Deliberate release only.** Recheck synced disconnected `Halted`, idle
guest and both recorded guard UIDs. Delete only the `hermes-rescue` binding
then policy with UID preconditions. Keep the launcher checks. Follow
[management recovery](../operations/velero-recovery.md#rescue-a-retained-hermes-os)
to restore the original network and console settings in Git with `Manual`,
verify SSH and projects and reverse only this hold's masks. Preserve prior
masks including root Docker. Release reviewed services, timers and export
in stages. Require a fresh capture and mirror before `Always`.

On failure stop the guest, restore disconnected `Halted` and retain or
reinstall and retest the guard before further work. Preserve the failed
copy. With no consumers, restore the verified rollback copy under lock
and repeat offline quarantine before any boot. Never enable a debug shell.

### Retire workstation storage

After confirming independent recovery, retire both claims, volumes and the
projects dataset. Remove empty child directories as well as images. The
[retirement observer](../../../ansible/roles/platform/templates/storage-check.yml.j2)
checks native inventory even after PV deletion. The [mount checks](../../../ansible/roles/platform/files/hermes-mounts.sh)
allow the empty Talos SSD bind rooted at `/mnt/hermes` on the same XFS
device as `/var`, or an absent SSD path. A foreign, stacked, nested or
nonempty target stops both platform teardown and the independent Talos reset.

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

## Cold platform handoff

Before first handoff, the recovery check rejects writable mounts of the pool,
its descendants and parents such as `/var/mnt` or `/`. The
[recovery check](../../../ansible/roles/platform/filter_plugins/storage.py)
allows the bootstrap ZFS node driver and its controlled Pods their specific
propagated `/host` mount for CSI. Verify that trusted driver and independently
stop privileged writers before recovery.

Recovery includes explicit namespaced PVC manifests and renders only
app-template charts declaring managed persistence. Validation compares that
selection with the full render and verifies both Velero schedules. Declare
new storage as standalone PVCs. Implicit StatefulSet claim templates cannot
be admitted by this recovery path.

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
