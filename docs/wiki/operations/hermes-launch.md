# Hermes launch checks

Purpose: keep a missing or misidentified disk from being created or used on a VM start.
Status: current. Reviewed against: `f86c8171` and this revision.

## What protects a start

On each new launcher Pod, a [mutating policy](../../../apps/workstations/hermes/manifests/guard-mutate.yaml)
prepends a read-only init container and removes the launcher's default
`fsGroup`. This avoids [kubelet ownership changes](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/#configure-volume-permission-and-ownership-change-policy-for-pods)
before the check. Both directories and files must already be accessible to
UID 107. These are plain filesystem PVCs without virtiofs or hotplug.

The [validating policy](../../../apps/workstations/hermes/manifests/guard-validate.yaml)
checks the mutated Pod. It matches launchers and any Pod referencing either
protected PVC, even without launcher labels. Only the `kubevirt-controller`
service account in `kubevirt` may create one. The controlling owner must be
the `kubevirt.io/v1` VirtualMachineInstance `hermes`. Other callers can update
ordinary Pod metadata while preserving owner references and containers.
Updates through `pods/ephemeralcontainers` are denied.

The first init container, `check-hermes-disks`, must run the approved script.
It mounts `root` and `projects` once each, read-only under `/disks`. The only
regular container, `compute`, mounts each disk once for writing under
`/var/run/kubevirt-private/vmi-disks` using the same volume names.
No other init container, including the restartable `guest-console-log`, may
use either disk. Devices, subpaths and alternate mounts are forbidden.

Both policies select only `workstations` and `hermes-smoke`. Argo installs
the validation binding before enabling mutation. Before changing policies
or disk identities, follow the [stop procedure](../apps/workstations/hermes.md#stop-or-recover)
from a separate operator machine. Confirm `Halted` in Git and Argo and
wait for the VMI and launcher to disappear. Keep the VM halted through
policy verification. Removing both policies would remove this protection.

KubeVirt [renders ordinary filesystem volumes](https://github.com/kubevirt/kubevirt/blob/v1.10.0/pkg/virt-controller/services/rendervolumes.go#L583-L631)
under [the volume names](https://github.com/kubevirt/kubevirt/blob/v1.10.0/pkg/storage/volumepath/volumepath.go#L27-L35).
The controller [waits for the running compute container](https://github.com/kubevirt/kubevirt/blob/v1.10.0/pkg/controller/controller.go#L498-L521)
before [handing off to the handler](https://github.com/kubevirt/kubevirt/blob/v1.10.0/pkg/virt-controller/watch/vmi/lifecycle.go#L406-L431).
That matters because the handler can [create a missing image](https://github.com/kubevirt/kubevirt/blob/v1.10.0/pkg/virt-handler/controller.go#L277-L292).
Recheck this order on upgrades.

## Expected identities

Disk preparation supplies an immutable `hermes-disk-identity` ConfigMap in the
VM namespace. Keep it separate from Git and retain verified identities off
the node. Each field is a string.

| Suffix after `root` or `projects` | Expected value |
| --- | --- |
| `Source` | Mount source after the filesystem type in `/proc/self/mountinfo` |
| `Path` | Filesystem-relative root in mountinfo field four |
| `Bytes` | Exact logical image size in decimal bytes |
| `UUID` | Lowercase GPT disk UUID for root or ext4 UUID for projects |

The [check](../../../apps/workstations/hermes/manifests/guard-script.yaml)
requires the enrolled read-only XFS and ZFS mounts with no nested mounts.
It requires regular files with exactly one hard link and checks their UID,
length, format markers and UUIDs. Full storage identity and filesystem checks belong to
offline disk admission. The guard uses only the standard library in its
container image. A missing image in the node cache requires a registry pull.

## Investigate a blocked launch

Set the VM to Halted in Git before repairing anything. Capture the Pod
events and check logs while they are available.

```sh
kubectl --context admin@homelab get mutatingadmissionpolicybinding,validatingadmissionpolicybinding
kubectl --context admin@homelab -n workstations get vm,vmi,pods,events
kubectl --context admin@homelab -n workstations logs "$POD" -c check-hermes-disks
```

An admission denial can leave only VMI events. Missing maps prevent the
container from starting. A failing check must leave `compute` unstarted.
Verify zero launchers and no other writers before inspecting storage.
Reconcile the mount source against the enrolled physical disk and dataset.
Never replace expected IDs with the values from an unexplained mount.

## Replace one lost disk

Use this only for confirmed loss. A missing mount, changed device name or
failed check alone is insufficient. If both images survive, use their
recorded UUIDs for [disk admission](../apps/workstations/hermes.md#admit-the-disks).
If replacement preparation was interrupted, follow
[interrupted disk preparation](../architecture/storage.md#recover-interrupted-disk-preparation)
before retrying.

1. Follow the [stop procedure](../apps/workstations/hermes.md#stop-or-recover).
   Verify Git and Argo agree on `Halted`, all VMIs and launchers are gone
   and no other writer or upgrade is active. Verify both PVs use `Retain`.
   Save claim and PV UIDs, paths and the identity map privately. Compare the
   physical mounts, dataset GUID and surviving UUID with off-node records.
2. Take the [storage lock](velero-recovery.md#coordinate-cold-storage-operations)
   for manual changes. If the lost disk is still bound, delete only its
   verified `workstations` PVC. Wait for its PV to be `Released` with the
   old claim UID. Delete only that PV object. Never clear `claimRef` or
   remove finalizers. Let Argo recreate the claim. Require a new UID,
   `Pending` and no matching PV. If already pending without a PV, skip
   deletion. Stop on any unexpected binding.
3. Preserve any remnants separately. The [disk helper](../../../ansible/roles/platform/files/hermes-disk.sh)
   requires the lost disk's child directory to be absent on verified storage.
   Leave its parent mount and the surviving image, claim and PV intact.
   Remove only the saved, now stale `workstations/hermes-disk-identity`
   ConfigMap after rechecking its UID. Release only your lock UID before
   running the playbook, which acquires its own lock.
4. If the projects dataset itself was lost, verify the pool and absence
   of that dataset before repeating `layout` with `hermes_dataset=new`.
   Record its new GUID. Run [admission](../apps/workstations/hermes.md#admit-the-disks)
   with `new` only for the lost disk.
   For example, after projects loss use `hermes_root=$ROOT_UUID` and
   `hermes_projects=new` for `prepare`. Record the replacement UUID, then
   if the OS survived, [quarantine it offline](../architecture/storage.md#quarantine-a-retained-system)
   **before** `bind`, including the independent VMI guard and tested console
   access. Include `-e hermes_rescue=true` on `bind`. Bind with both
   UUIDs. Verify the [new immutable map and bindings](../../../ansible/roles/platform/files/hermes.py)
   and unchanged surviving UIDs before starting.
5. With a retained OS follow [isolated recovery](velero-recovery.md#keep-workstation-storage-separate).
   Update the [projects mount](../../../ansible/roles/hermes_guest/tasks/projects.yml)
   with the new ext4 UUID before resuming work and re-clone repositories.
   With a new SSD, provision Debian and restore the verified SSD export.

## Rehearse on disposable disks

On the production cluster run this only **before either production PV
exists**, with production `Halted` and both claims unbound. The
[admission helper](../../../ansible/roles/platform/files/hermes.py) checks
overlapping PVs across both parent paths, even for `hermes-smoke`.
Never unbind a surviving PV or relax the checks to run a drill.

For projects-only recovery with the root PV bound, run the
[console and rollback rehearsal](../architecture/storage.md#quarantine-a-retained-system)
on a **separate disposable cluster** with isolated storage matching the
production platform, KubeVirt, launcher policies and guest configuration.
Alternatively, verify recorded success from a prior matching rehearsal
that still covers the current rescue procedure. Require disconnected login,
sudo under masks, shutdown, cleanup, external halt and offline rollback.
Stay halted without that proof. Repeat the live rescue guard probes on
production regardless.

Verify the rehearsal context and apply the [writer hold](../architecture/storage.md#hold-workstation-writers)
there. Use a new `hermes-smoke` namespace and temporary manifests outside
the checkout. Stop if smoke resources or directories already exist.

1. Copy the [root](../../../apps/workstations/hermes/manifests/hermes-root.pvc.yaml)
   and [projects](../../../apps/workstations/hermes/manifests/hermes-projects.pvc.yaml)
   claims and the [check ConfigMap](../../../apps/workstations/hermes/manifests/guard-script.yaml)
   into that namespace. Keep their names. Set the claims' `spec.volumeName`
   to `hermes-smoke-root` and `hermes-smoke-projects` respectively.
2. Copy the [VM](../../../apps/workstations/hermes/values.yaml) from
   `rawResources.hermes.manifest`. Set `metadata.name: hermes`, namespace
   `hermes-smoke` and `spec.runStrategy: Halted`. Under `spec.template.spec`
   remove `networks` and `domain.devices.interfaces`, set `domain.devices.autoattachPodInterface`
   to false and replace the cloud-init secret reference with inline
   `userData: "#cloud-config\n{}"`. For the console drill also set
   `domain.devices.autoattachSerialConsole: true` and
   `domain.devices.logSerialConsole: false`. Create only these smoke objects.
3. Run [prepare and bind](../apps/workstations/hermes.md#admit-the-disks)
   with `hermes_namespace=hermes-smoke` both times. Use two new images,
   then their recorded UUIDs. Save the claim and PV UIDs. Verify the paths are exactly
   `/var/mnt/hermes/smoke` and `/var/mnt/dpool/hermes-projects/smoke`.
4. Hold the [storage lock](velero-recovery.md#coordinate-cold-storage-operations)
   during the drill and cleanup. Change one fixture at a time while stopped. Use a
   temporary helper with only those two host directories mounted, running
   as UID 107. Move each affected `disk.img` aside in its own directory
   first. Keep originals intact. Remove the helper before starting.

| Fault | Disposable fixture |
| --- | --- |
| Missing root | Leave the root image name absent. |
| Truncated projects | Create a 4 KiB file under the projects image name. |
| Swapped disks | Put a sparse copy of each original under the opposite image name. |
| Wrong identity | Create a same-size sparse ext4 projects image with a different UUID. |
| Wrong mount | Save the smoke identity data and recreate only that immutable smoke map with an incorrect `projectsPath`. This tests the path comparison without remounting the host. |

For each fault record file absence or size, owner, modification time and
sampled content hashes. Try `Manual` with `virtctl -n hermes-smoke start hermes`,
then `Always` without a start command. Capture the failed check and verify
`compute` never started. Return to `Halted` and wait for zero VMIs and
launchers between attempts. Check the files remain unchanged. Restore the
originals or map before the next fault. Confirm a valid pair boots.

Verify both bindings, check the validating policy for CEL warnings and
confirm the guard completed before `compute` started. Use server-side dry
runs on the disposable launcher. An annotation update should succeed and
an ephemeral container update should fail. Replay the Pod create request
before mutation with a fresh name and the same owner and labels. Require
denial for a different caller. Under the controller identity on an isolated
cluster, try an extra init mount, sidecar mount, duplicate compute mount
and volume device separately. Verify each denial comes from the expected
rule. Stop the smoke VM. On failure keep production Halted, restore the last
compatible policies and controller through Git and repeat the drill.

For cleanup verify the smoke VM is stopped, helpers are gone and both PVs
still reference the recorded smoke claims. In `hermes-smoke` delete the VM,
claims and two guard maps. Verify both smoke PVs are `Released` with the old UIDs before
deleting those PV objects. Remove only the two verified smoke images and
their empty child directories. Remove the empty test namespace. Recheck
that neither smoke PV remains and production storage is unchanged. Release
only your lock UID.

## Sources

- [Hermes VM](../../../apps/workstations/hermes/values.yaml)
- [Workstations project](../../../argocd/projects/workstations.appproject.yaml)
- [Launcher Pod template](https://github.com/kubevirt/kubevirt/blob/v1.10.0/pkg/virt-controller/services/template.go#L764-L784) for the VMI owner and pod security context

## Related pages

- [Hermes](../apps/workstations/hermes.md)
- [KubeVirt](../apps/kubevirt/kubevirt.md)
- [Storage](../architecture/storage.md)
