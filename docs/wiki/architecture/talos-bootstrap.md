# Talos and platform bootstrap

Purpose: identify the physical node, rebuild its control plane and admit the correct storage before starting workloads.
Status: current. Reviewed against: `1614d44e` and this revision.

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

Flash the [Image Factory disk image](../decisions/talos-image-factory.md) to
the system SSD. Set `TALOS_NODE` to the reserved address required by the
[physical target checks](../../../ansible/roles/talos/tasks/target_inputs.yml),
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
DHCP address on the same LAN. It must differ from the final reserved address. Set `TALOS_MAINTENANCE_FINGERPRINT` to the padded base64 SHA-256
public-key fingerprint from the trusted physical console or first-contact
record. First contact requires this fingerprint. Every maintenance read and
configuration submission verifies the same key. The final endpoint uses authenticated
Talos credentials. Every apply checks the system disk and NIC. Foundation, claim
preparation, handoff and platform teardown also match the Kubernetes node's
hardware UUID and InternalIP to that endpoint.

## Kubelet serving certificates

The [control-plane patch](../../../ansible/roles/talos/files/controlplane-patch.yaml)
enables `rotate-server-certificates` in a `KubeletConfig` document. Keep the
[CSR approver](../apps/kube-system/kubelet-csr-approver.md) deployed so initial
requests and subsequent renewals can be approved. Kubernetes signs these
certificates with the cluster CA trusted by VictoriaMetrics and metrics-server.
The default self-signed serving chain no longer needs a Git-managed CA pin.

For an existing node, deploy and verify the approver first. Extract only the
`KubeletConfig` document from the tracked patch to a temporary file. Set
`KUBELET_PATCH_FILE` to its path and preview the patch.

```sh
talosctl -e "$TALOS_NODE" -n "$TALOS_NODE" patch mc --mode=no-reboot \
  --dry-run --patch "@${KUBELET_PATCH_FILE:?}"
```

Then apply the same command without `--dry-run`.
Do not apply the entire bootstrap patch as an operational shortcut. This
targeted change must preserve the node's active and staged storage policy.
Talos may restart kubelet when the setting changes; do not force a node reboot.

On a fresh build, platform foundation installs the approver before reading the
storage observer's logs. It retries the reads while the first serving certificate
is issued.

Verify a `kubernetes.io/kubelet-serving` CSR from `system:node:homelab` becomes
`Approved,Issued`. Verify the certificate actually served on port 10250 against
the Kubernetes cluster CA with the `homelab` hostname. Then check
`up{job="kubelet"} == 1`, fresh pod CPU/memory samples and `kubectl top pods -A`.
If issuance stalls, inspect the CSR and approver logs; do not blindly approve
unvalidated requests or disable TLS verification.

## T3 sandbox profile

[Talos generation](../../../ansible/roles/talos/tasks/generate.yml) installs the
[T3 seccomp profile](../../../ansible/roles/talos/files/t3-seccomp.yaml) through
`machine.seccompProfiles`. The [apply check](../../../ansible/roles/talos/tasks/apply.yml)
rejects an older cached configuration that would remove or replace it. Run
`task talos:gen` before the next full apply if that check reports a stale file.

On an existing node check for pending changes and preview the standalone patch
privately. Keep the machine configuration and its diff out of logs and Git.

```sh
talosctl -e "$TALOS_NODE" -n "$TALOS_NODE" patch mc --mode=no-reboot \
  --dry-run --patch @ansible/roles/talos/files/t3-seccomp.yaml
```

For initial installation require a diff adding only the named profile. Stop
if it would remove other profiles, change unrelated settings or require a
reboot. After approval repeat without `--dry-run`. For updates compare the
existing entry and verify a single replacement. Check the [T3 startup
test](../apps/selfhosted/t3.md#build-and-upgrade) on a new pod. Existing
processes retain their original filter. For rollback stop T3 first, restore
the previous profile through a reviewed targeted patch and recreate the pod
only with a compatible image.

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

On a fresh node, run `task cluster:create`. It verifies the clean tracked
checkout against canonical `master` using workstation SSH, resolves the Talos
identity from 1Password, and rechecks the verified revision before generating
and applying the configuration. During first contact, it applies the standalone
`zfs-service` setting `ZPOOL_IMPORT_PATH=/dev/null` and checks its rendered
status before submitting the control plane configuration. At the final
authenticated address it checks the restriction, loads the ZFS kernel module
and confirms the running extension imported no pool. It finishes by bootstrapping
etcd, verifying the healthy local voting member and issuing kubeconfig.

Clear both maintenance variables once the node moves to its final address.
For an interrupted apply after that transition, run `task talos:apply` at the
final address. Use `task talos:gen` to regenerate the configuration and
`task talos:bootstrap` to resume an interrupted etcd bootstrap. Platform
installation starts separately after pool release and reboot.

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

The release task uses the live, authenticated machine configuration. It stages
only the `zfs-service` policy and verifies that the active configuration and
every other staged document are intact. The four paths take effect on the next
planned reboot. Serialize release with other Talos configuration changes. If a
release was interrupted or verification failed after staging, keep the node
running and inspect both active and persistent machine configurations before a
manual or Tuppr reboot. A pending configuration blocks another release.
After reboot, `task platform:foundation` checks the active policy, physical
pool, member identities and live dataset mounts before installing CSI. On its
first enrollment set `ZFS_POOL_GUID`; the immutable `kube-system/storage-identity`
records the expected GUID and system SSD by-id for subsequent checks. See
[storage architecture](storage.md) for the restore and GitOps release sequence.

## Rebuild from Git and Velero

Keep the GitOps root held, enroll the physical disks and pool, and restore the application claims from Velero before handoff. Inspect the bound CSI handle, dataset GUID and content of each restored claim. The [Velero recovery procedure](../operations/velero-recovery.md) covers the writable recovery bucket, destination checkpoints and handoff evidence.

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
for its external credentials.

## Intentional teardown

Both teardown commands require `TALOS_DESTROY_CONFIRM` to equal the recorded
boot SSD serial in `TALOS_INSTALL_SERIAL`. They verify the physical node and
Kubernetes context, then stop if any OpenEBS ZFS CSI PersistentVolume or
`ZFSVolume` record remains.

`task platform:destroy` deletes the GitOps root Application and uninstalls the
bootstrap Helm releases in reverse order. `task cluster:destroy` performs that
teardown, verifies the boot disk again, then resets Talos with
`--wipe-mode=system-disk` and reboots the node.

## Sources

- [Operator tasks](../../../Taskfile.yaml) and [Talos secret reference](../../../ansible/roles/cli_secrets/files/talos.env)
- [Talos defaults](../../../ansible/roles/talos/defaults/main.yml) and [machine configuration generation](../../../ansible/roles/talos/tasks/generate.yml)
- [Physical target checks](../../../ansible/roles/talos/tasks/target.yml)
- [First-boot ZFS restriction](../../../ansible/roles/talos/tasks/preseed_zfs.yml) and [four-member release](../../../ansible/roles/talos/tasks/release_zfs.yml)
- [Platform teardown](../../../ansible/roles/platform/tasks/destroy.yml) and [Talos system-disk reset](../../../ansible/roles/talos/tasks/reset.yml)
- [Storage admission](../../../ansible/roles/platform/tasks/storage_mounts.yml)
- [Upgrade targets](../../../apps/platform-system/tuppr/manifests) and [generation checks](../../../ansible/roles/talos/tasks/validate_generation.yml)
- [Cached machine configuration checks before applying](../../../ansible/roles/talos/tasks/apply.yml)
- [Platform bootstrap](../../../ansible/roles/platform/tasks/bootstrap.yml) and [GitOps release](../../../ansible/roles/platform/tasks/release_root.yml)

## Related pages

- [GitOps delivery](gitops-delivery.md)
- [Backup and recovery](backup-recovery.md)
- [Secrets](secrets.md)
