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

The daily `selfhosted/restic-maintenance` job uses the original
`restic-cloud-approval` ConfigMap. An existing approved mirror continues
without operator action, including after its approved snapshot is pruned
locally. Old Jobs keep their original commands during rollout. To stop
download checks immediately, switch between runs and confirm the old
`restic-cloud-drill` and maintenance Jobs have finished.

The job verifies the local repository ID, freezes its rclone configuration for
that run, and requires the `restic-cloud` crypt remote with filename encryption
off and content encryption on. Before writing, it checks that the remote
config has the local config's size and that the approved snapshot's full ID
names a nonempty object. If its local copy survives, its size must match too.
A missing marker or a different repository lacking these objects stops the job.

Keep the established B2 account, bucket, prefix, crypt password and salt in
Bitwarden's `restic_b2_rclone_config`. A B2 access-key rotation for the same
destination needs no approval change. Metadata cannot authenticate the crypt
password or salt, distinguish a complete cloned mirror or detect same-size
corruption. Save the original crypt settings independently. If the crypt key
is lost or must change, stop copying to that prefix. Seed a separate prefix
from verified local data using the replacement key.

### Enable a new mirror

Keep the maintenance job disabled until the dedicated B2 prefix is seeded.
On a trusted machine, verify the decrypted local repository ID and restore
a representative file from your chosen full `SNAPSHOT_ID`. Mount a held,
read-only copy of that repository at `$SOURCE` and use the intended private
`RCLONE_CONFIG`. Confirm the prefix is empty and publish snapshots last:

```sh
set -eu
umask 077
rclone lsf restic-cloud: --recursive > "$PRIVATE_DIR/remote-objects"
test ! -s "$PRIVATE_DIR/remote-objects"
test -s "$SOURCE/.htpasswd"
test -s "$SOURCE/snapshots/$SNAPSHOT_ID"
rclone copy "$SOURCE" restic-cloud: --size-only --exclude '/locks/**' --exclude '/snapshots/**' --exclude '/.zfs/**'
rclone copy "$SOURCE/snapshots" restic-cloud:snapshots --size-only
kubectl -n selfhosted create configmap restic-cloud-approval --from-literal=snapshot-id="$SNAPSHOT_ID"
```

For a populated mirror, verify its location and crypt settings from trusted
records and choose a locally verified snapshot present there before creating
a missing approval. Keep the operator-owned ConfigMap outside Argo tracking.
A deliberate Restic config migration requires updating the mirror config
from the verified local repository before resuming the job.

### Daily copy and local integrity

The uploader checks destination metadata without downloading object bodies.
It lists local snapshot IDs, copies new or different-sized packs, indexes
and keys, refreshes the mutable `.htpasswd`, then publishes snapshots. Remote
objects remain in place when local retention removes their source. A failed
upload stops the job before retention. On Mondays a successful local prune
and 10% data check update `home_ops_restic_integrity_last_success_timestamp_seconds`.
Grafana tracks that weekly timestamp and the daily backup jobs. Verify file
contents locally during checks or after an actual recovery.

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
for new CSI filesystems alongside retained originals. Run `task platform:foundation`.
It starts the private read-only repository and binds the fresh chart-owned
claims before releasing its storage lock. If preparation was interrupted,
`task platform:claims` retries that step. [Platform bootstrap and handoff](../architecture/talos-bootstrap.md)

### Restore a freshly prepared claim

Run one command per claim. It shows the current PVC UID, dataset and newest
appdata snapshot covering its namespace. Review the plan and type `RESTORE`
to use those exact identities. Enter cancels. For example:

```sh
task restic:recover-claim namespace=media claim=bazarr
```

For a read-only preview, add `confirm_restore=false`. Supply `snapshot=<full-ID>`
to select an older backup. For unattended execution, use the UID and full snapshot
ID from a reviewed plan. Supplying both without confirmation previews it.

```sh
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
