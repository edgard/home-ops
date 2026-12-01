# Kubernetes Restic restore runbook

Purpose: recover existing Kubernetes appdata and verify the independent copy of the shared Restic repository.
Status: current. Reviewed against: `dae123f8` and this revision.

## Repository and backups

The server uses the retained local `selfhosted/restic-repo` claim at
`/var/mnt/dpool/restic`. Its startup checks the pool verification marker for
the current boot, the mounted ZFS filesystem `dpool/restic`, the original
`.htpasswd`, and the decrypted repository ID. Supply the existing
`restic_server_password` and `restic_repository_id` from Bitwarden. Keep the
original repository, HTTP credentials and workstation endpoint during recovery.

Kubernetes clients use `rest:http://restic.selfhosted.svc.cluster.local:8000/`.
The workstation endpoint is `rest:http://restic.edgard.org:8000/`. Record the actual workstation snapshot families and known-good IDs
in that same repository when testing recovery. Only the Kubernetes maintenance job performs retention.

The namespace backup CronJobs run daily.
Each mounts its enumerated appdata claims read-only, verifies source mounts and
repository identity, and backs up `/data/appdata/<namespace>` with host
`homelab` and tag `appdata`. Claim directories within both these snapshots and
older aggregate snapshots use `/data/appdata/<namespace>/<actual-pvc-name>`.
The shared media and dump filesystems are outside this backup. When adding a persistent application,
add its actual claim to the namespace job and verify a snapshot containing it.
The [platform-system job](../apps/platform-system/platform-system-backup.md) captures SQLite and VictoriaMetrics with their online snapshot mechanisms. Other namespace jobs read live files. Use native application backups or a
writer-quiesced copy for database-consistent recovery points.

## Offsite copy and retention

Keep the established B2 bucket, prefix, encryption password/salt, and crypt
settings in the scoped Bitwarden item `restic_b2_rclone_config`. The supplied
rclone configuration must define the `restic-cloud` crypt remote with
`filename_encryption = off` over the existing B2 destination. Preserve
independent access to these settings and the Restic password for disaster
recovery. The home-automation reader can fetch only
`selfhosted/restic-credentials`.

### Enroll the destination

For an **existing approved mirror**, keep its original bucket, prefix, crypt
keys and filename settings. Before rollout, identify the configuration that
last passed the old daily job's content checks and the independently verified
full snapshot ID stored in the old approval. Confirm that these settings,
the Restic repository ID and the B2 destination still match the recovery
records. Schedule the cutover between runs of both old cloud jobs. Check the
CronJobs, Jobs and Pods in `selfhosted` by owner reference. Confirm that no
`restic-maintenance` or `restic-cloud-drill` Job is active before rollout.
Suspending a CronJob stops new runs. An existing Job keeps its old commands
and can still download B2 objects. After Argo reconciles, confirm the drill
CronJob and its active Pods are gone and the maintenance CronJob projects
`restic-cloud-approval-v2` before allowing its next run. The new uploader
runs daily at 04:00 in the CronJob controller's time zone. Missing approval
stops both copying and Monday's local checks.

On a trusted machine, use a private file with the exact bytes that Bitwarden
projects as `rclone.conf` and mount the verified local repository or its
held read-only snapshot at `$SOURCE`. Keep the Restic password in a private
file. This migration uses object metadata and makes no object-body requests.
For an old approval, get its already verified ID from the selected cluster:

```sh
SNAPSHOT_ID=$(kubectl -n selfhosted get configmap restic-cloud-approval -o jsonpath='{.data.snapshot-id}')
```

For an **intentionally new destination**, keep scheduling disabled and
confirm that its dedicated prefix is empty. Starting with a verified held,
read-only repository, run a local `restic check` and restore an application
file from the selected snapshot into a private temporary directory. Verify
its contents and record its full snapshot ID as `SNAPSHOT_ID`. Copy packs,
indexes, keys, config and the original authentication file first. Publish
snapshot metadata last:

```sh
set -eu
umask 077
rclone lsf restic-cloud: --recursive > "$PRIVATE_DIR/remote-objects"
test ! -s "$PRIVATE_DIR/remote-objects"
test -s "$SOURCE/.htpasswd"
rclone lsf --files-only "$SOURCE/snapshots" > "$PRIVATE_DIR/snapshot-ids"
test -s "$PRIVATE_DIR/snapshot-ids"
rclone copy "$SOURCE" restic-cloud: --size-only --exclude '/locks/**' --exclude '/snapshots/**' --exclude '/.zfs/**'
rclone copy "$SOURCE/snapshots" restic-cloud:snapshots --size-only --files-from "$PRIVATE_DIR/snapshot-ids"
```

Preserve the source throughout an interrupted seed. Confirm its identity
and list the destination metadata before continuing. For a populated mirror
without a prior approval, establish its account, bucket, prefix and crypt
keys from trusted recovery records, and select a locally verified snapshot
present at that destination. If the destination cannot be identified, keep
copying disabled.

For either destination, bind the full rclone configuration and the local
repository config to an immutable approval. Set `RCLONE_CONFIG` to the exact
private config file, `RESTIC_PASSWORD_FILE` to the original repository password
file and `RESTIC_REPOSITORY_ID` to the independently retained ID. Use the
correct Kubernetes context. The old marker may refer to a snapshot pruned
from the local repository but still present in the append-only mirror.
Prefer a snapshot that can be restored and verified locally. If keeping a
previously approved, locally pruned ID, set `RECORDED_SNAPSHOT_SIZE` from
its protected recovery record. Without that size, choose a locally verified
snapshot still listed in the mirror. Enrollment, rotation and recurring
checks use only remote listings or object headers.

```sh
set -eu
case "$SNAPSHOT_ID" in ""|*[!0-9a-f]*) exit 1 ;; esac
test "${#SNAPSHOT_ID}" -eq 64
actual_id=$(restic -r "$SOURCE" --no-lock cat config | jq -er .id)
test "$actual_id" = "$RESTIC_REPOSITORY_ID"
config_size=$(wc -c < "$SOURCE/config" | awk '{print $1}')
remote_config=$(rclone lsf --files-only --format ps --separator : restic-cloud:config)
test "$remote_config" = "config:$config_size"
if test -f "$SOURCE/snapshots/$SNAPSHOT_ID"; then
  file_hash=$(sha256sum "$SOURCE/snapshots/$SNAPSHOT_ID")
  test "${file_hash%% *}" = "$SNAPSHOT_ID"
  size=$(wc -c < "$SOURCE/snapshots/$SNAPSHOT_ID" | awk '{print $1}')
else
  size=${RECORDED_SNAPSHOT_SIZE:?Choose a locally verified snapshot or supply its protected recorded size}
fi
case "$size" in ""|0*|*[!0-9]*) exit 1 ;; esac
remote_snapshot=$(rclone lsf --files-only --format ps --separator : "restic-cloud:snapshots/$SNAPSHOT_ID")
test "$remote_snapshot" = "$SNAPSHOT_ID:$size"
cloud_hash=$(sha256sum "$RCLONE_CONFIG")
repo_hash=$(sha256sum "$SOURCE/config")
kubectl -n selfhosted create configmap restic-cloud-approval-v2 \
  --from-literal=snapshot-id="$SNAPSHOT_ID" --from-literal=snapshot-size="$size" \
  --from-literal=rclone-config-sha256="${cloud_hash%% *}" \
  --from-literal=repo-config-sha256="${repo_hash%% *}" --dry-run=client -o json |
  jq '.immutable = true' | kubectl create -f -
```

The operator creates the approval directly in `selfhosted`. Keep it free of
Argo tracking metadata and owner references. The CronJob only mounts it, so
pruning the old drill or replacing a Job leaves both approval ConfigMaps in
place. The previous approval can coexist with the new one. Rotation of credentials,
an edit to the rclone config, or a Restic repository config change invalidates
approval. Pause scheduled maintenance, let active Jobs finish, and keep the
previous configuration and a verified local copy. For credential rotation,
separately establish that the account, bucket, prefix and crypt keys still
match. For an intentional Restic config migration, use the repository's
documented migration procedure, verify the local repository and restore,
then update the encrypted mirror's config deliberately from the verified
source. Compare the resulting remote object metadata with the verified
local files before authorizing it.
Replace the immutable approval under the same name only after the new
identity is verified, then resume scheduling.

### Daily copy and local integrity

The maintenance Job checks the mounted pool, local repository ID and both
approved fingerprints before copying. It checks the remote config's size
and the approved snapshot's name and size through the crypt remote.
These metadata checks consume no object payload and cannot detect same-size
remote corruption or prove that a file remains recoverable. When recovery is
needed, verify restored bytes on the recovery machine.

The Job lists the local snapshot IDs, copies new or different-sized encrypted
packs, indexes and other repository objects, refreshes the small mutable
`.htpasswd` even if its length and timestamp match, then publishes snapshots.
It skips locks and leaves remote-only objects in place, including workstation
history and locally retired snapshots. Monitor B2 storage separately.
On Mondays after a successful mirror, local retention and a 10% data check
update `home_ops_restic_integrity_last_success_timestamp_seconds`. Grafana
monitors the daily backup jobs and the age of this weekly check. An overdue
alert warrants inspecting the failed Job, its schedule and its last success.

```sh
kubectl get cronjobs -A -o custom-columns='NAMESPACE:.metadata.namespace,JOB:.metadata.name,SCHEDULE:.spec.schedule,ZONE:.spec.timeZone,LAST-SCHEDULE:.status.lastScheduleTime,LAST-SUCCESS:.status.lastSuccessfulTime' | grep -E 'NAMESPACE|home-automation-backup|media-backup|platform-system-backup|restic-(backup|maintenance)'
```

## Restore one application

Use these commands with a running cluster, existing bound claims, the
verified repository server and their owning Argo Applications. The default
preview and Ansible check mode read snapshot metadata. `latest` resolves the
newest matching aggregate or namespace snapshot per application namespace.
The plan displays the full snapshot ID, namespace, claim, destination dataset
and workload replica counts. An explicit snapshot ID pins the source.
Each invocation resolves the current PVC UID, CSI dataset, Helm owner and
Argo tracking identity again. Compare the destination UID and dataset with
the preview before proceeding if a claim may have been recreated.

```sh
task restic:restore app=paperless
task restic:restore app=paperless snapshot="$SNAPSHOT_ID" confirm_restore=true
```

The transaction acquires the exclusive `selfhosted/restic-restore-lock`,
pauses cluster-wide Argo application reconciliation, suspends relevant CronJobs
and waits for their existing Jobs to drain. It scales down selected application
writers and requires their claims to have no active Pod consumers. A Job in
each application's namespace checks the actual ZFS dataset and mounts the
bound claims at `/restore/<claim>`. Restic restores only the explicitly pinned
subtree, removes extra destination files, and verifies restored content.
Legacy aggregate snapshots use the existing xattr exclusion. New native-ZFS
snapshots restore their supported metadata. Successful completion returns
workloads, CronJobs and the controller to their captured configuration.

If execution stops, inspect the restore Job and the lock's
`plan.json`, `cronjobs.json`, and `controller-replicas` entries.
Inspect recovery data before restarting writers. The lock prevents concurrent
or accidental reruns. After manually finishing or rolling back that transaction,
return the recorded settings, remove its inspected Job and then remove the
lock. Keep a copy of the recovery record until application checks pass.

### Preserve the current data before an in-place restore

The hourly ZFS snapshot can predate the last application writes. To preserve
the exact state a restore will replace, run the confirmed playbook in step
mode after reviewing the pinned plan. Set the same explicit `KUBECONFIG` and
`KUBE_CONTEXT` in both terminals. For a single app:

```sh
.venv/bin/ansible-playbook --step ansible/playbooks/restic-restore.yml \
  -e restic_restore_mode=app -e "restic_restore_app=$APP" \
  -e "restic_restore_snapshot=$SNAPSHOT_ID" -e restic_restore_confirm=true
```

Answer `y` through **Require every selected claim to have zero running consumers**.
At **Restore and verify each application**, leave the prompt unanswered. In the
second terminal, save the original plan and snapshot exactly its selected
datasets while the writers, schedulers and Argo controller remain stopped.

```sh
set -eu
umask 077
k() { kubectl --kubeconfig "$KUBECONFIG" --context "$KUBE_CONTEXT" "$@"; }
k -n selfhosted get configmap restic-restore-lock -o json > "$PRIVATE_DIR/restore-lock.json"
jq -er '
  .metadata.uid as $tx | (.data["plan.json"] | fromjson) |
  [.[].claims[] | if .dataset == ("dpool/k8s/pvc-" + .uid)
    then .dataset + "@before-restore-" + $tx else error("unexpected dataset") end] |
  unique | if length > 0 then .[] else error("empty plan") end
' "$PRIVATE_DIR/restore-lock.json" > "$PRIVATE_DIR/rollback-snapshots"
k -n kube-system exec -i deploy/storage-maintenance-health -c check -- sh -ec '
  zfs() { chroot /host /usr/local/sbin/zfs "$@"; }
  test "$(chroot /host /usr/local/sbin/zpool get -Hp -o value guid dpool)" = "$POOL_GUID"
  set --
  while IFS= read -r snapshot; do set -- "$@" "$snapshot"; done
  test "$#" -gt 0
  zfs snapshot "$@"
  zfs hold home-ops-restore "$@"
  zfs get -Hp -o name,value guid "$@"
  zfs holds -H "$@"
' < "$PRIVATE_DIR/rollback-snapshots" > "$PRIVATE_DIR/rollback-proof"
```

Check the saved GUID and hold for every snapshot before answering `c` to
continue. A failure leaves the restore paused for inspection. To recover
the pre-write version, stop all restore Jobs and consumers and compare the
saved snapshot and destination identities. On a fenced dataset whose checkpoint
is still the newest snapshot, `zfs rollback "$snapshot"` discards later file
changes. When newer snapshots exist, keep them and recover the held source
through a read-only clone and checksum-verified copy. Verify every selected
claim and the application before resuming its writers. Release the holds and
retire selected rollback snapshots only after acceptance.
[OpenZFS rollback](https://openzfs.github.io/openzfs-docs/man/master/8/zfs-rollback.8.html)
and [Ansible step mode](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_startnstep.html)

## Restore all appdata

```sh
task restic:restore-all
task restic:restore-all confirm_restore=true
```

An explicit historical aggregate snapshot can cover all namespaces. To pin
different modern snapshots in one transaction, save a private JSON object
mapping each selected namespace to the full ID from its preview. Use the
same file for both invocations.

```sh
task restic:restore-all snapshot="$(jq -c . "$PINS")"
task restic:restore-all snapshot="$(jq -c . "$PINS")" confirm_restore=true
```

A modern
snapshot from one namespace cannot restore another namespace. Restore-all
requires its planned namespace/claim names and Argo owners to match the
current Helm-rendered appdata inventory, with the declared exclusions. Full
preview therefore needs access to the pinned app chart. Single-app recovery
uses its live Argo resource inventory. Media and repository storage have their
own recovery procedures.

## New cluster or lost etcd state

Rebuild a fresh control plane from Git and Bitwarden. Keep the Talos identity,
pool identity, and independent Restic credentials available off-node. Fence
the old node and give the recovery node exclusive access to the pool. Preserve
original datasets, held snapshots and backups throughout recovery. Allow space
for new CSI filesystems alongside retained originals. Run
`task platform:foundation` and `task platform:claims` before releasing Argo.
These prepare the private read-only repository endpoint and new chart-owned
claims. [Platform bootstrap and handoff](../architecture/talos-bootstrap.md)

### Restore a freshly prepared claim

Choose the complete 64-character snapshot ID that covers the namespace. Read
the PVC UID from that cluster. Use the same ID and UID for preview and execution.

```sh
claim_uid=$(kubectl -n "$namespace" get pvc "$claim" -o jsonpath='{.metadata.uid}')
task restic:recover-claim namespace="$namespace" claim="$claim" uid="$claim_uid" snapshot="$snapshot"
task restic:recover-claim namespace="$namespace" claim="$claim" uid="$claim_uid" snapshot="$snapshot" confirm_restore=true
```

The role checks the foundation ownership annotation, exact PVC/PV and CSI
volume, absent GitOps owners and consumers, private read-only repository,
and the actual snapshot directory. The Job checks its mounted ZFS source
and requires an empty destination immediately before restoring. It reads the
repository without locking through the read-only endpoint and verifies the
restored subtree. The cluster-wide recovery lock excludes handoff and other
restore operations. Inspect `restic-recover-<PVC-UID>` in the target namespace
for the result. A failed execution retains its Job and lock for inspection.
Keep writers stopped and inspect the lock, Job, immutable receipt and matching
held destination snapshot for the exact PVC UID before releasing a lock. If
the restore failed or no valid checkpoint was recorded, preserve the partial
destination for investigation and prepare a fresh empty claim for a new
verified restore. Never grant handoff on the strength of the Job alone.

A successful cold restore records its source snapshot and the current PVC,
dataset and held destination snapshot in an immutable ConfigMap. The first
`task platform:handoff` checks every current ordinary claim against these
receipts, its live bindings, native GUIDs, the named recovery hold and zero
bytes written since the checkpoint. Run application and database checks
appropriate to the restored dataset. Preserve recovery sources through a
new backup and a verified restore. [Platform bootstrap and handoff](../architecture/talos-bootstrap.md)

If the local repository was lost, download the B2 mirror into an empty
filesystem for disaster recovery. Verify its decrypted repository identity,
workstation and application snapshots, and representative restores locally. Recover the original HTTP
authentication file and decryption credentials before attaching the server.
Keep the cloud copy and other recovery sources intact throughout selection.

## Sources

- [Selfhosted backup, server and cloud maintenance](../../../apps/selfhosted/restic/values.yaml)
- [Home automation backup](../../../apps/home-automation/home-automation-backup/values.yaml)
- [Media backup](../../../apps/media/media-backup/values.yaml)
- [Restore task entry points](../../../Taskfile.yaml)
- [Snapshot and claim selection](../../../ansible/roles/restic/filter_plugins/restic_restore.py)
- [Restore transaction](../../../ansible/roles/restic/tasks/execute.yml)
- [Restore a new claim before handoff](../../../ansible/roles/restic/tasks/cold.yml)
- [Namespace restore Job](../../../ansible/roles/restic/templates/restore-job.yml.j2)

## Related pages

- [Backup and recovery architecture](../architecture/backup-recovery.md)
- [Storage](../architecture/storage.md)
- [Platform bootstrap](../architecture/talos-bootstrap.md)
