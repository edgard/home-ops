# Talos and platform bootstrap

Purpose: identify the physical node, rebuild its control plane and admit the correct storage before starting workloads.
Status: current. Reviewed against: `bcbbe16f` and this revision.

## Identify the node

Retain the cluster's Talos identity in the 1Password Homelab vault, the boot
SSD's whole-disk by-id path and serial, and the Ethernet port's permanent MAC.
Also keep the numeric `dpool` GUID and the four data partition UUIDs in the
operator's recovery inventory. On an enrolled cluster the pool GUID is in
`kube-system/storage-identity` and the authenticated Talos resource
`extensionserviceconfigs zfs-service` gives the four approved by-partuuid paths.
Record replacement disks when their identities change. The
[storage architecture](storage.md) defines the required physical pool, dataset
properties and media and backup repository layout.

Use the [Image Factory installer](../decisions/talos-image-factory.md) on
the target SSD. Set `TALOS_NODE` to the final reserved address,
`TALOS_INSTALL_DISK` to the SSD's whole-disk by-id path,
`TALOS_INSTALL_SERIAL` to its serial and `TALOS_UPLINK_MAC` to the
physical port's permanent MAC. The generated configuration names the node
`homelab`, binds the port to `br0` and preserves the bridge's DHCP reservation.
The Talos installation selector requires the selected serial and by-id path,
with wiping disabled. When Talos omits the SSD serial, also set
`TALOS_INSTALL_WWID` to its independently recorded NAA identifier. The role
checks the live WWID, the serial suffix on the exact ATA by-id and any serial
the kernel does report. Regenerate the machine configuration with these inputs
when replacing the boot device.

For a new node, set `TALOS_MAINTENANCE_NODE` to the physical NIC's initial
DHCP address. Set `TALOS_MAINTENANCE_FINGERPRINT` to the padded base64 SHA-256
public-key fingerprint from the trusted physical console or first-contact
record. Each maintenance read and configuration submission then verifies the
same key. The final endpoint uses authenticated Talos credentials. Every apply
checks the system disk and NIC before submitting configuration. Platform
operations also match the Kubernetes node's hardware UUID and InternalIP
against that endpoint.

## Kubelet serving certificates

The [control-plane patch](../../../ansible/roles/talos/files/controlplane-patch.yaml)
enables `rotate-server-certificates` in a `KubeletConfig` document. Keep the
[CSR approver](../apps/kube-system/kubelet-csr-approver.md) deployed so initial
requests and subsequent renewals can be approved. Kubernetes signs these
certificates with the cluster CA trusted by VictoriaMetrics and metrics-server.
The default self-signed serving chain no longer needs a Git-managed CA pin.

For an existing node, deploy and verify the approver first. Extract only the
`KubeletConfig` document from the tracked patch to a temporary file. Preview a
targeted patch:

```sh
talosctl -e "$TALOS_NODE" -n "$TALOS_NODE" patch mc --mode=no-reboot \
  --dry-run --patch @<file>
```

Then apply the same command without `--dry-run`.
Do not apply the entire bootstrap patch as an operational shortcut. This
targeted change must preserve the node's active and staged storage policy.
Talos may restart kubelet when the setting changes; do not force a node reboot.

During the initial migration, merging the consumer trust changes before applying
this Talos setting temporarily stops Kubernetes resource metrics and kubelet
scrapes. Apply the targeted patch promptly after the approver is ready. For a
fresh build, platform foundation installs the approver before kubelet-dependent
observer log reads and retries those reads while the first certificate is issued.

Verify a `kubernetes.io/kubelet-serving` CSR from `system:node:homelab` becomes
`Approved,Issued`. Verify the certificate actually served on port 10250 against
the Kubernetes cluster CA with the `homelab` hostname. Then check
`up{job="kubelet"} == 1`, fresh pod CPU/memory samples and `kubectl top pods -A`.
If issuance stalls, inspect the CSR and approver logs; do not blindly approve
unvalidated requests or disable TLS verification.

## CPU power preference

The [control-plane patch](../../../ansible/roles/talos/files/controlplane-patch.yaml)
sets the Ryzen 9 3900X's energy performance preference to `balance_power`.
The active `amd-pstate-epp` driver chooses frequencies under load and can
still boost. The patch names each of the 24 CPU frequency policies on this
node. On replacement hardware, check the available policies and supported
preferences before reusing the patch.

Read the current preference and available choices through the Talos API:

```sh
talosctl -e "$TALOS_NODE" -n "$TALOS_NODE" read /sys/devices/system/cpu/cpufreq/policy0/energy_performance_preference
talosctl -e "$TALOS_NODE" -n "$TALOS_NODE" read /sys/devices/system/cpu/cpufreq/policy0/energy_performance_available_preferences
```

To restore the previous policy, set the same EPP keys to
`balance_performance` in both the tracked patch and the live configuration.
A targeted `talosctl patch mc --mode=no-reboot` accepts the SysfsConfig
document on this Talos version. Use `--dry-run` before applying it and read
back the preference across the policies afterward.

## First boot and pool enrollment

The four data HDDs can stay attached. Set `DEBUG_IMAGE` to a trusted Linux
debug image or local archive with a shell, util-linux `nsenter` and standard
coreutils. Host administration uses `talosctl debug --namespace inmem`.
`task talos:gen` generates the machine and client configuration.
`task talos:apply` first sends the standalone `zfs-service` setting
`ZPOOL_IMPORT_PATH=/dev/null`, checks its rendered status while Talos is
still in maintenance, then applies the control plane with that restriction.
At the final authenticated address it verifies the setting, loads the explicit
ZFS kernel module and confirms the running extension imported no pool.
Clear both maintenance variables after this transition. If the bridge changed
addresses before an interruption, rerun at the final address.

`task cluster:create` generates and applies this configuration and bootstraps
fresh etcd. It pauses before platform installation while pool discovery is
disabled. For an interrupted fresh bootstrap, `task talos:bootstrap` checks
the local etcd member's health, voting status and advertised endpoints before
issuing kubeconfig. Use a fresh bootstrap for the normal Git and Velero recovery. If deliberately recovering a separately saved etcd snapshot, choose that path before either fresh bootstrap command.

To enroll storage, export the independently recorded `ZFS_POOL_GUID` and
`ZFS_MEMBER_PARTUUIDS`. The latter is a space-separated list of four lowercase
GPT partition UUIDs. After confirming exclusive ownership of the pool, run
the release task with its GUID.

```sh
TALOS_ZFS_RELEASE_CONFIRM="$ZFS_POOL_GUID" task talos:release-zfs
```

With discovery disabled, the task requires an empty imported-pool list.
It limits discovery to the four partitions and imports the numeric GUID
read-only, with mounting and cache-file updates disabled. It checks that the four online leaves
are partitions on different disks, all separate from the system SSD, verifies
the permanent dataset properties and exports the pool. If OpenZFS requires a
forced import, first establish exclusive ownership and recover a cleanly
exported pool before retrying this task.

The task stages the four verified partition paths for the next planned reboot.
After reboot, `task platform:foundation` checks the active policy, physical
pool, member identities and live dataset mounts before installing CSI. On its
first enrollment set `ZFS_POOL_GUID`; the immutable `kube-system/storage-identity`
records the expected GUID and system SSD by-id for subsequent checks. See
[storage architecture](storage.md) for the restore and GitOps release sequence.

## Rebuild from Git and Velero

Keep the GitOps root held, enroll the physical disks and pool, and restore the application claims from Velero before handoff. Inspect the bound CSI handle, dataset GUID and content of each restored claim. The [Velero recovery procedure](../operations/velero-recovery.md) covers the writable recovery bucket, destination checkpoints and handoff evidence.

## Optional native etcd recovery

For a deliberate maintenance capture, save a native snapshot to private off-node storage with the original Talos identity, component versions and physical storage records. Keep operator access and the archive on encrypted storage.

```sh
umask 077
talosctl -e "$TALOS_NODE" -n "$TALOS_NODE" etcd snapshot "$SNAPSHOT"
```

If choosing this recovery path, isolate the replacement node from application clients and remote writers before starting the API. Preserve the pool discovery restriction and the matching Talos identity. At the single-node bootstrap recovery stage use `talosctl -e "$TALOS_NODE" -n "$TALOS_NODE" bootstrap --recover-from "$SNAPSHOT"`, then verify etcd membership and health. Restored Kubernetes controllers may already reference local storage. Keep Argo, workload writers and schedules paused until current physical enrollment and bindings have been verified.

## Retire the former Talos backup grant

On the running node, inspect the active and staged machine configuration. Apply a targeted Talos configuration patch removing only `os:etcd:backup` from `machine.features.kubernetesTalosAPIAccess.allowedRoles`. Preserve the existing `os:admin` grant for Tuppr, the `platform-system` namespace and unrelated machine configuration. Verify the effective configuration and Tuppr's Talos service account after the patch. A Git change updates generated configuration; applying the narrow live change is a separate operator action.

## Routine operation

Ordinary `task talos:apply` preserves the active discovery policy and stops
if a different machine configuration is already staged. A member replacement
changes its partition UUID. Once the pool is healthy and resilvering has
finished, update the recovery inventory and run the same explicit release
with the new four UUIDs. On an enrolled node the task verifies the mounted
pool in place and stages the changed paths for a planned reboot. Repeating
release with the existing paths verifies the pool without staging another
configuration.

Tuppr handles Talos and Kubernetes upgrades when Argo applies their committed
targets. Talos uses native single-node handling with no custom backup or
storage checks; its reboot takes the whole homelab offline. The
[Tuppr procedure](../apps/platform-system/tuppr.md#operational-note) covers
progress, retry and suspension for emergency intervention. Configuration
generation reads the same target versions and the bootstrap patch's Factory
installer, requiring its image tag to match the Talos target.
Before contacting the node, `task talos:apply` checks the cached machine
configuration's installer and all five Kubernetes component image tags against
the current targets. Run `task talos:gen` to refresh a stale configuration.

The workload PID and mount namespaces in Talos 1.14 remain isolated. OpenEBS
and maintenance Pods use explicit host mounts and the host's ZFS extension tools.

Platform foundation renders the [Envoy Gateway CRD chart](../apps/platform-system/envoy-gateway-crds.md)
from the GitOps pin and values. Foundation checks the backup dataset at storage admission and HTTPRoute discovery before installing Argo CD. See
[operator credential maintenance](../operations/secrets-maintenance.md)
for its external credentials. Platform removal forwards its timeout through
the Kubernetes collection's Helm `wait_timeout` parameter.

## Sources

- [Operator tasks](../../../Taskfile.yaml) and [Talos secret reference](../../../ansible/roles/cli_secrets/files/talos.env)
- [Talos defaults](../../../ansible/roles/talos/defaults/main.yml) and [machine configuration generation](../../../ansible/roles/talos/tasks/generate.yml)
- [Physical target checks](../../../ansible/roles/talos/tasks/target.yml)
- [First-boot ZFS restriction](../../../ansible/roles/talos/tasks/preseed_zfs.yml) and [four-member release](../../../ansible/roles/talos/tasks/release_zfs.yml)
- [Storage admission](../../../ansible/roles/platform/tasks/storage_mounts.yml)
- [Upgrade targets](../../../apps/platform-system/tuppr/manifests) and [generation checks](../../../ansible/roles/talos/tasks/validate_generation.yml)
- [Cached machine configuration checks before applying](../../../ansible/roles/talos/tasks/apply.yml)
- [Platform bootstrap](../../../ansible/roles/platform/tasks/bootstrap.yml) and [GitOps release](../../../ansible/roles/platform/tasks/release_root.yml)

## Related pages

- [GitOps delivery](gitops-delivery.md)
- [Backup and recovery](backup-recovery.md)
- [Secrets](secrets.md)
