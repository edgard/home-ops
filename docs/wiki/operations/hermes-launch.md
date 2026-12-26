# Hermes launch checks

Purpose: keep a missing or misidentified disk from being created or used on a VM start.
Status: current. Reviewed against: `1e93e73c` and this revision.

## What protects a start

On each new launcher Pod, a [mutating policy](../../../apps/workstations/hermes/manifests/guard-mutate.yaml)
prepends a read-only init container and removes the launcher's default
`fsGroup`. This avoids [kubelet ownership changes](https://kubernetes.io/docs/tasks/configure-pod-container/security-context/#configure-volume-permission-and-ownership-change-policy-for-pods)
before the check. Both directories and files must already be accessible to
UID 107. These are plain filesystem PVCs without virtiofs or hotplug.

The [validating policy](../../../apps/workstations/hermes/manifests/guard-validate.yaml)
also matches consumers of either protected PVC. It rejects missing mutation,
the wrong VM owner, altered check commands and unexpected claim or mount
paths. Both policies select only `workstations` and the disposable
`hermes-smoke` namespace. The validation binding precedes mutation in Argo.
Keep the VM Halted when changing the policies or disk identities. Removing
both policies would also remove this protection.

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

Before admitting real disks, exercise Manual and Always starts on disposable
bound claims. Check missing, truncated, swapped and incorrectly mounted
images. Record the rejection, unstarted compute container and unchanged
file metadata and sampled content. Confirm a valid pair boots and shuts
down. Clean up only the disposable resources.

Use the same VM and claim names in `hermes-smoke` with
`hermes-smoke-root` and `hermes-smoke-projects` as the PV names. Keep the
test VM disconnected and use empty cloud-init data. Copy the immutable
check script to that namespace. The storage playbook's `hermes-smoke`
selection uses a `smoke` subdirectory on each filesystem. Use only these
fixtures to test faults. Never change a real guest image to exercise a failure.

## Sources

- [Hermes VM](../../../apps/workstations/hermes/values.yaml)
- [Workstations project](../../../argocd/projects/workstations.appproject.yaml)
- [Launcher Pod template](https://github.com/kubevirt/kubevirt/blob/v1.10.0/pkg/virt-controller/services/template.go#L764-L784) for the VMI owner and pod security context

## Related pages

- [Hermes](../apps/workstations/hermes.md)
- [KubeVirt](../apps/kubevirt/kubevirt.md)
- [Storage](../architecture/storage.md)
