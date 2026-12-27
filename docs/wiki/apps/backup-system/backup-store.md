# Backup object store

Purpose: operate the local backup bucket, its B2 replica, and recovery after an interrupted mirror or pool loss.
Status: current. Reviewed against: `f0700333` and this revision.

The private S3 endpoint is `https://backups.edgard.org`. Velero writes under
`backups/velero/` and standalone Kopia writes under `backups/workstations/`.
The gateway builds two prefix-scoped accounts from External Secrets before it
opens the data listener. Each client can list its own prefix and manage its
objects. Gateway administration stays on loopback. The retained local PV binds
`dpool/backups` on the enrolled node. A current-boot marker and the exact ZFS
mount must pass before the gateway can write.

## Enroll the mirror

Provision a dedicated private B2 bucket with 30 days of noncurrent versions and
a single bucket-restricted **Read and Write** application key for replication
and recovery. Backblaze's web-console preset also grants permanent file
version deletion. The nightly job uses native B2 hide-on-delete and leaves
old versions for the configured lifecycle. Keep hard-delete and purge
commands out of the mirror workflow. Keep the key and the bucket name in the `backup_b2`
1Password item independently of the cluster. Confirm the effective B2 lifecycle in the account console. It must keep all current files and delete versions 30 days after hiding, including prior receipts. Compare the observed date and policy with the incident recovery window. Configure the native rclone B2
remote `replica:` with this key. Keep the local S3 client keys and both
repository passwords independently recoverable as well.

Wait for all four Velero namespace repositories, a completed Velero backup,
and the workstation repository with a successful snapshot. Pause capture,
expiration and repository maintenance for the first comparison. Allow pending
uploads to finish. Read the local dataset GUID with
`zfs get -Hp -o value guid dpool/backups` on the enrolled node. Use that
number and the independently verified destination bucket in a private shell.
For a first enrollment, authenticate the B2 CLI with the same bucket key and verify the bucket has no file versions, including hidden ones. Retain any existing history and use the recovery procedure for a previously enrolled bucket.

```sh
set -eu
scratch=$(mktemp -d)
kubectl -n backup-system exec deploy/backup-store -c app -- \
  sh /scripts/identity /store/buckets/backups "$guid" "$bucket" > "$scratch/enrollment"
b2 ls --versions --recursive "b2://$bucket" > "$scratch/destination"
test ! -s "$scratch/destination"
rclone copyto "$scratch/enrollment" "replica:$bucket/mirror-control/enrollment" --immutable
kubectl -n backup-system create configmap backup-mirror-enrollment \
  --from-literal="dataset-guid=$guid" --from-literal="bucket=$bucket" --dry-run=client -o json \
  | jq '.immutable = true' | kubectl create -f -
```

Preserve the exact enrollment file independently outside this bucket and
cluster, with the receipt history for each approved identity. A matching
hash downloaded from the same bucket alone cannot establish enrollment.

The B2 approval records the dataset GUID, bucket and checksums of all five
Kopia repository descriptors. It stays outside the mirrored prefixes. The
first seed adds missing objects and verifies all keys and hashes. Conflicting
or extra destination keys prevent publication. The scheduled job needs both
the ConfigMap and the matching external approval.

For the first seed, compare the keys visible through each S3 account with the
copied objects while writers remain paused. Set up rclone S3 remotes
`gateway-velero:` and `gateway-workstations:` for the private endpoint with
their respective credentials, region `us-east-1`, path-style access, and
`no_check_bucket = true`. The nightly job already checks each payload against
the frozen POSIX source. Compare a multipart object through both actual S3/B2
read paths with `rclone cat` and a local SHA-256 checksum. Confirm the
selected Velero backup name and workstation snapshot ID before resuming the
writers.

```sh
for prefix in velero workstations; do
  rclone lsf "gateway-$prefix:backups/$prefix/" -R --files-only > "$scratch/source"
  rclone lsf "replica:$bucket/$prefix" -R --files-only > "$scratch/copy"
  LC_ALL=C sort "$scratch/source" > "$scratch/source.sorted"
  LC_ALL=C sort "$scratch/copy" > "$scratch/copy.sorted"
  diff -u "$scratch/source.sorted" "$scratch/copy.sorted"
done
```

## Retry and monitor

The nightly Job freezes `dpool/backups@home-ops-b2-pending`. It mounts this
exact snapshot read-only in a private container mount namespace, then drops
all Linux capabilities before running rclone. The freeze container stages its packaged
CA bundle alongside rclone so the transfer can verify the B2 HTTPS certificate.
The B2 key sees only the
dedicated bucket. A failed transfer or check preserves the snapshot for the
next attempt. Snapshot retention can consume pool space while writes
continue. Inspect the Job status, pool capacity and snapshot usage before
intervening.

```sh
kubectl -n backup-system get cronjob backup-store-mirror
kubectl -n backup-system get pods -l app.kubernetes.io/controller=mirror
kubectl -n backup-system logs "$pod" -c freeze
kubectl -n backup-system logs "$pod" -c transfer
kubectl -n backup-system logs "$pod" -c app
```

The job dry-runs its deletion cap before applying changes. A run planning more
than 1,000 removals stops before writing. Investigate the key list and
retention changes before changing that limit. A completed sync requires exact
membership and a SHA-1 for every object in both published prefixes, including
multipart payloads. The Job writes and reads back
`mirror-control/last-verified` before releasing its snapshot. The receipt
records creation time as `snapshot-created-unix`. After matching the verified
GUID, the release container atomically publishes that time for
[Node Exporter](../platform-system/node-exporter.md). Compare
`home_ops_b2_snapshot_timestamp_seconds` with the receipt and monitor
`kube_cronjob_status_last_successful_time` for `backup-store-mirror`.
A successful retry of an old snapshot leaves the replica overdue. Verify
the next fresh run. On rollout, let active Jobs finish first. An existing
mirror can alert until the first verified run publishes the new metric.

### Run a manual mirror

Prefer the automatic retry from the retained snapshot. For an immediate
manual retry, first suspend the CronJob through GitOps and confirm
`.spec.suspend` is true on the live CronJob. Enumerate Jobs with the mirror
workload's pod-template labels and wait until each has a terminal condition.
Kubernetes applies `Forbid` only to Jobs started by its own CronJob
controller. Use one fixed manual Job name so the API rejects a concurrent
retry. If a Job with that name already exists, inspect it and delete it only
after it has finished. Restore the schedule in Git after the retry finishes.

```sh
test "$(kubectl -n backup-system get cronjob backup-store-mirror -o jsonpath='{.spec.suspend}')" = true
kubectl -n backup-system get jobs -o json | jq -e '
  [.items[] | select(.spec.template.metadata.labels["app.kubernetes.io/instance"] == "backup-store"
    and .spec.template.metadata.labels["app.kubernetes.io/controller"] == "mirror")
   | select(any(.status.conditions[]?; (.type == "Complete" or .type == "Failed") and .status == "True") | not)]
  | length == 0'
kubectl -n backup-system create job backup-store-mirror-retry --from=cronjob/backup-store-mirror
kubectl -n backup-system wait --for=condition=complete job/backup-store-mirror-retry --timeout=12h
```

After the manual Job reaches a terminal state, restore the normal trigger
in Git and verify that the live CronJob reports `.spec.suspend=false`.
Check its next scheduled time and the published freeze timestamp. A failed
run leaves the pending snapshot for the next retry.

## Recover a checked B2 view

For [Hermes](backup-checks.md#confirm-the-offsite-generation), the workstation
mirror carries the export and its separate verification proof. Check the
intended generation and digest against a receipt-pinned restore. A successful
retry can still publish an older freeze.
For proof, run the dedicated verifier with the independent Job evidence,
approved enrollment and selected B2 upload ID. It stages the entire
workstation prefix, not just the two snapshots. Browsing a cached S3 view
or reading the proof from that same view is not offsite confirmation.

An interrupted sync can expose a mixture of generations at the bucket head.
Use the external receipt's B2 **server upload timestamp**, including
milliseconds, to reconstruct a completed point. Inspect the uploaded
`mirror-control/last-verified` versions using the B2 console or
`b2_list_file_versions`. A historical receipt's `uploadTimestamp` identifies
the point after that sync's last verified data write. Its contents identify
the frozen snapshot GUID. B2's 30-day noncurrent lifecycle bounds this
point-in-time reconstruction. The current checked backup can include much
older application recovery points.

Follow [Select a verified B2 generation](../../operations/velero-recovery.md#select-a-verified-b2-generation) to match the receipt and enrollment and verify the downloaded contents. Stage a writable scratch S3 copy for Velero and a read-only Kopia connection for workstation recovery. Keep the selected historical source separate from both recovery clients.

After pool loss, suspend the mirror, keep local writers stopped, and
rehydrate the checked prefixes into the new bucket. Compare the full local
key set and contents with the chosen checked B2 view. If the current B2 head
is partial, first reconcile it to that same checked point under the incident
operator's control and verify equality. Re-enroll the physical dataset GUID
and the five repository descriptors only after equality. Update the external
approval and replace the immutable ConfigMap during this handoff. A changed
enrollment forces another exact comparison against the current destination
before any outbound write. A descriptor change after a deliberate repository
migration similarly requires independent verification and re-enrollment.

## Sources

Edit the [programs](../../../../apps/backup-system/backup-store/scripts) listed in
[the ConfigMap](../../../../apps/backup-system/backup-store/manifests/backup-store-scripts.configmap.jsonnet). Run
`task generate:check` to verify the imports.

- [Gateway, retention PV, job and External Secrets](../../../../apps/backup-system/backup-store/manifests)
- [Mounts, private route, schedule and container privileges](../../../../apps/backup-system/backup-store/values.yaml)
- [VersityGW POSIX object layout](https://github.com/versity/versitygw/wiki/POSIX-Backend)
- [rclone B2 version and multipart checksum behavior](https://rclone.org/b2/)
- [B2 file-version upload timestamps](https://www.backblaze.com/apidocs/b2-list-file-versions)

## Related pages

- [Velero](velero.md)
- [Storage](../../architecture/storage.md)
- [Backup and recovery](../../architecture/backup-recovery.md)
