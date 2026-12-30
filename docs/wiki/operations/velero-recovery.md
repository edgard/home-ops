# Restore application PVCs with Velero

Purpose: Recover an application into an isolated namespace or release a rebuilt cluster after its PVCs have been restored and verified.
Status: current. Reviewed against: `beba907a` and this revision.

## Keep workstation storage separate

During cold recovery, leave the [workstation disks](../architecture/storage.md#workstation-disks)
unpublished. The [handoff](../../../ansible/roles/platform/tasks/inspect_bindings.yml)
checks both PV names even if claims are absent. An orphan PV can bind when
Argo creates its claim. Stop and investigate it before releasing GitOps.
For existing bindings, verify the VM is stopped and the committed desired
state is `Halted`. Check the physical disks and claim UIDs independently
before a deliberate start. Do not use Velero to create replacement images.

### Rescue a retained Hermes OS

Follow the [stop procedure](../apps/workstations/hermes.md#stop-or-recover).
Withdraw the route and admin grant, suspend the dedicated capture, confirm
`Halted` in Git and wait for zero VMIs and launchers. Remove both `interfaces`
and `networks` and set `domain.devices.autoattachPodInterface: false` in
[the VM](../../../apps/workstations/hermes/values.yaml). Attach the unlogged
serial console and install and test the [independent rescue guard](../architecture/storage.md#quarantine-a-retained-system)
before disk work. Verify the synced spec. A disconnected NIC alone does not
stop local work. **Never rely on
interrupting GRUB to install the hold.**

1. [Hold workstation writers](../architecture/storage.md#hold-workstation-writers).
   Keep the original and a verified rollback copy. Before any boot or bind,
   [quarantine the retained OS offline](../architecture/storage.md#quarantine-a-retained-system),
   including after projects loss. Record every changed unit and its original
   state. Check both manager masks (`user@.service` and the actual instance),
   system and per-user timers, gateway, screen, Docker, export, cron and
   network agents. Audit local overrides and other schedulers. Stop on
   missing evidence. Never give a live guest or another helper the same disk.
2. After clean detach, [admit both disks](../apps/workstations/hermes.md#admit-the-disks)
   with the verified UUIDs and `-e hermes_rescue=true` on **bind**. Keep
   both claims and launcher guards. Switch only to `Manual` after sync.
   Rehearse a trusted, operator-only console on disposable media first.
   SSH keys cannot unlock a console login. If no such console is available,
   stay offline and use trusted rescue media instead of enabling a debug shell.
3. On the disconnected boot verify only loopback, the masks and inactive
   units, no Hermes processes or running jobs, and the expected host and
   operator fingerprints. Check `lsblk -o NAME,SERIAL,FSTYPE,UUID,MOUNTPOINTS`
   and `/usr/local/bin/hermes-check-projects`. After deliberate projects loss
   expect the old UUID check to fail and require an empty, unmounted
   `/srv/projects`. Power off. Wait for the VMI and launcher to disappear.
   Keep the NIC disconnected on any unexpected result.
4. Return to disconnected `Halted`. Under the storage lock remove the
   temporary console access offline. [Release the rescue guard](../architecture/storage.md#quarantine-a-retained-system)
   only after verifying cleanup and the retained SSH access and network
   policy. Restore only the primary masquerade network, its fixed MAC,
   ports and console settings in Git with `Manual`. Keep the secondary
   bridge and SSH alias withdrawn until the [guest LAN protections](../apps/workstations/hermes.md)
   are verified and the address is reserved. After sync start
   with the masks still in place. Use [forwarded SSH](../apps/workstations/hermes.md#provision-the-guest)
   as `debian` after matching the host fingerprint. For a new projects UUID
   repeat guest provisioning with that UUID and `--tags hermes_projects`.
   This [restricted run](../../../ansible/roles/hermes_guest/tasks/main.yml)
   [updates the mount](../../../ansible/roles/hermes_guest/tasks/projects.yml)
   without starting the user manager. Require `hermes-check-projects` to pass.
5. Reverse **only** this hold's changes using the saved unit files, links,
   owners and enablement. Keep prior masks, including root Docker. Reload
   systemd. Restore management access first. Review restored jobs, user
   timers, container restart policies, duplicate gateways and access records
   before releasing the user manager and [one gateway and desktop](../apps/workstations/hermes.md#upgrade-and-recover).
   Resume reviewed timers and export last. Recheck the private route and
   require a fresh [capture and verified mirror](../apps/backup-system/backup-checks.md#hermes-ssd-export)
   before restoring `Always`. On failure return to the disconnected hold,
   preserve both copies and investigate offline.

## Select a recovery point

Start a dedicated recovery shell in the repository root. Create a private directory on the first run. On an interrupted recovery, set `PRIVATE` to the existing directory with its receipt, target record and lock UID.

```sh
set -eu
umask 077
PRIVATE=$(mktemp -d)  # First run only
```

For a workstation file, [stage the verified B2 generation](#select-a-verified-b2-generation) and [restore the file](#restore-a-workstation-file-from-b2). Same-bucket B2 scratch works without a cluster. For a fresh control plane, stage the generation if needed and follow the [bootstrap sequence](#bootstrap-a-fresh-control-plane).

For PVC recovery, use the Velero CLI release pinned in the [application metadata](../../../apps/backup-system/velero/app.yaml). Once the control plane is available, set `KUBECONFIG` and `KUBE_CONTEXT` to the verified target and define the CLI commands in the recovery shell.

```sh
export KUBECONFIG KUBE_CONTEXT
k() { kubectl --kubeconfig "${KUBECONFIG:?}" --context "${KUBE_CONTEXT:?}" "$@"; }
v() { velero --kubeconfig "${KUBECONFIG:?}" --kubecontext "${KUBE_CONTEXT:?}" -n backup-system "$@"; }
k get nodes -o wide
```

Once the local or recovery Velero server has synchronized the selected completed backup, set `BACKUP` to its name and inspect the archive.

```sh
v backup get
v backup describe "$BACKUP" --details
v backup download "$BACKUP" --output "$PRIVATE/backup.tar.gz"
```

Compare the archived PVCs and each completed DataUpload's `.spec.sourceNamespace` and `.spec.sourcePVC` with the claims needed for this recovery. The backup must contain a usable snapshot ID for each of those claims. Inspect the downloaded archive with `tar -tzf` and `tar -xOzf`. The archived PVC's labels, name and namespace identify the restore target. The original DataUpload objects may already have expired in the cluster. Record the backup ID/name and verification results outside the target.

## Restore one claim from the local store

For an Atuin drill, confirm its archived PVC has `app.kubernetes.io/instance=atuin`, then use a new namespace. The normal destination claim must be absent. The resource and namespace selectors below keep other workloads out of the drill.

```sh
DRILL="atuin-drill-$(date -u +%Y%m%d%H%M%S)"
k create namespace "$DRILL"
v restore create "$DRILL" --from-backup "$BACKUP" \
  --include-namespaces selfhosted --namespace-mappings "selfhosted:$DRILL" \
  --include-resources persistentvolumeclaims --selector 'app.kubernetes.io/instance=atuin'
v restore describe "$DRILL" --details
k -n backup-system get datadownloads -l "velero.io/restore-name=$DRILL"
k -n "$DRILL" get pvc
```

Require one completed DataDownload with the expected destination and one bound PVC. Mount the restored PVC in an isolated verifier and copy the SQLite database **and its WAL/SHM sidecars** to private writable scratch. Run `PRAGMA integrity_check` on the scratch copy and read a known history record. The Atuin database is `atuin.db` at the root of its PVC. Record the result before releasing the drill namespace and its retained PV/dataset through the normal storage procedure. [Atuin volume and database path](../../../apps/selfhosted/atuin/values.yaml)

For an actual replacement of live application data, first restore into isolation and verify it. Coordinate the owning Argo application and all writers before a cutover. Inspect the live binding and hold a rollback snapshot. Keep the original PVC/PV and retained dataset until the replacement passes the application check. An existing PVC can cause Velero to skip volume restoration. Inspect `DataDownload` completion on the actual destination before restarting writers.

## Recover Hindsight

Check both schedules and cold recovery discovery for both Hindsight claims.
Verify completed DataUploads by UID for each. Restrict backup access because
the [grant claim](../../../apps/selfhosted/hindsight/manifests/hindsight-chatgpt.persistentvolumeclaim.yaml)
contains renewable credentials. Its distinct instance label `hindsight-chatgpt`
must exclude it from the DB drill. Never activate a production grant copy in
isolation. For lost or stale access, [re-enrol](secrets-maintenance.md#hindsight)
under the writer fence without restoring PostgreSQL.

Use the single-claim drill above with source namespace `selfhosted`, selector
`app.kubernetes.io/instance=hindsight` and a fresh isolated namespace.
Verify only the DB [claim](../../../apps/selfhosted/hindsight/manifests/hindsight-db.persistentvolumeclaim.yaml)
and its completed DataUpload by UID. Require one completed DataDownload and
a bound destination with a separate dataset. Leave production bindings alone.

Start only the matching PG16 and pgvector image on the copy, with data and
WAL intact. Verify existing PGDATA before startup to prevent empty bootstrap.
Wait for crash recovery, inspect database integrity with `pg_amcheck`, check
extension versions, migration revision, vector dimensions and valid indexes.
Check the restricted role can authenticate. Align its password locally with
the isolated Secret if the backup predates rotation. Keep production secrets,
routes and writers out of the drill.

Inspect queued work before starting the matching API and embedded worker.
Keep the API stopped until external processing is approved and an independent
isolated grant is enrolled on fresh storage. Rebuild the model cache,
verify authenticated recall of the pre-backup marker and test a synthetic
write on the copy. Record recovery point, elapsed time and results.
For replacement, withdraw routing, stop the API and DB through GitOps and
verify no writers before switching storage. Preserve failed data. Never
downgrade across incompatible schema or vector changes. Restore a compatible
pre-upgrade point and obtain approval for any lost interval. Recheck
[credentials](secrets-maintenance.md#hindsight) and
[service acceptance](../apps/selfhosted/hindsight.md#access-and-verification)
before releasing clients.

## Recover Forgejo

Use the [Forgejo procedure](../apps/selfhosted/forgejo.md) and the [recovery shell](#select-a-recovery-point). A routine drill restores **only a copy**. Leave the live server, vault access, runner and registrations alone.

Keep mail out of recovery. Disable both [mail settings](../apps/selfhosted/forgejo.md#outbound-mail)
in the server hold and through private checks and initial release. Never add
mail credentials to the six-key verifier or grant it ESO access. If the item
is unavailable, [withdraw the mapping](secrets-maintenance.md#forgejo-mail)
before cold bootstrap. After recovery review queued messages and recipients
before a separate production activation and delivery test.

### Select and verify Forgejo data

For every tested backup keep private evidence outside the cluster. Record the backup ID and time, completed DataUpload and snapshot ID, source `selfhosted/forgejo` UID, PV and CSI handle, running image and configuration revision, and matching [enrollment record](../../../apps/selfhosted/forgejo/operator/enroll.py) with its retained key versions. The enrollment version can predate the backup. Verify both the scheduled upload and its [offsite generation](#select-a-verified-b2-generation). A missing or failed transfer must trigger [coverage checks](../../../apps/backup-system/backup-checks/scripts/coverage.py). Scheduled backups capture live state. Restoring one can lose writes since the snapshot.

Before a rehearsal, seed a disposable private repository with refs, an LFS file, an issue, a binary attachment and a random, single-line repository Actions secret named `RECOVERY_PROBE`. Independently record the numeric repository ID, ref IDs and issue text. Save SHA-256 checksums of the files and exact secret bytes without recording the plaintext secret. Verify them after a restart. Choose a completed backup taken after seeding. Confirm the [claim label](../../../apps/selfhosted/forgejo/manifests/forgejo.persistentvolumeclaim.yaml) uniquely identifies the archived PVC.

```sh
DRILL="forgejo-drill-$(date -u +%Y%m%d%H%M%S)"
k create namespace "$DRILL"
v restore create "$DRILL" --from-backup "${BACKUP:?}" \
  --include-namespaces selfhosted --namespace-mappings "selfhosted:$DRILL" \
  --include-resources persistentvolumeclaims --selector 'app.kubernetes.io/instance=forgejo' --wait
v restore describe "$DRILL" --details
k -n backup-system get datadownloads -l "velero.io/restore-name=$DRILL" -o yaml
k -n "$DRILL" get pvc -o wide
```

Require a completed restore, exactly one completed DataDownload matching the snapshot and destination, and one Bound claim named `forgejo`. [Trace its binding](#verify-and-release-writers) through to a distinct retained dataset. Record the drill namespace UID and verify the data retains the original owner. Stop on any discrepancy.

### Start the isolated verifier

Use the server image and bootstrap files from the recorded revision. Check the [verifier](../../../apps/selfhosted/forgejo/recovery/verifier.pod.yaml) image against that release and adjust the image anchor on a private copy if needed. Set `IDENTITY` to the independently preserved, byte-exact identity record. Set `PROBE_REPO_ID` and `PROBE_SHA256` from the saved evidence. Only for ordinary recovery of a snapshot without fixtures, explicitly set **both** to `absent`. Never skip a failed probe.

Provide a disposable, unprivileged TCP control reachable over the Pod network.
Set `CONTROL_IPV4` to its non-loopback IPv4 address, listening on port 443.
Do not use the live Forgejo endpoint or a credentialed service. Remove the
control after the test.

Place only the six [server fields](../../../apps/selfhosted/forgejo/manifests/forgejo-credentials.externalsecret.yaml) from the matching 1Password versions in a new private `$PRIVATE/keys` directory, named by Secret key. Preserve exact bytes including the signing key's final newline. Do not copy a live Kubernetes Secret or grant access to the [vault store](../../../apps/platform-system/external-secrets/manifests/onepassword-store.clustersecretstore.yaml). Keep credentials out of output and command arguments.

```sh
app=apps/selfhosted/forgejo
forgejo_drill() {
  case "${DRILL:?}" in
    forgejo-drill-*) k -n "$DRILL" "$@" ;;
    *) return 1 ;;
  esac
}
keys="${PRIVATE:?}/keys"
forgejo_drill create secret generic forgejo-credentials \
  --from-file="$keys/SECRET_KEY" --from-file="$keys/INTERNAL_TOKEN" \
  --from-file="$keys/JWT_SECRET" --from-file="$keys/LFS_JWT_SECRET" \
  --from-file="$keys/ACTIONS_ID_TOKEN_KEY" --from-file="$keys/INSTALLATION_ID"
forgejo_drill create configmap forgejo-bootstrap --from-file="$app/scripts/start.sh" --from-file="$app/config/app.ini"
forgejo_drill create configmap forgejo-recovery --from-file="$app/recovery/isolate.py" --from-file="$app/scripts/check.php"
forgejo_drill create configmap forgejo-evidence \
  --from-literal=CONTROL_IPV4="${CONTROL_IPV4:?Disposable listener on port 443}" \
  --from-literal=IDENTITY_SHA256="$(shasum -a 256 < "${IDENTITY:?}" | cut -d ' ' -f1)" \
  --from-literal=PROBE_REPO_ID="${PROBE_REPO_ID:?}" --from-literal=PROBE_SHA256="${PROBE_SHA256:?}"
forgejo_drill create -f "$app/recovery/verifier.pod.yaml"
forgejo_drill wait --for=condition=Ready pod/forgejo-verifier --timeout=5m
forgejo_drill logs forgejo-verifier -c isolate
forgejo_drill logs forgejo-verifier -c database
forgejo_drill port-forward --address 127.0.0.1 pod/forgejo-verifier 3000:3000 2222:2222
```

1. The [first init container](../../../apps/selfhosted/forgejo/recovery/isolate.py) has only `NET_ADMIN` and its scripts. It first requires working IPv4 and IPv6 TCP controls and the expected Kubernetes DNS answer. It installs default drops in the Pod network namespace and requires both working loopbacks, blocked controls and separate IPv4, IPv6 and DNS drop counters. An isolated temporary virtual link exercises IPv6 even on a single-stack cluster. If baseline probes or isolation fail, leave the server stopped. Rehearse a failure on a fresh copy by omitting `NET_ADMIN` and confirm no later container starts.
2. The [identity check](../../../apps/selfhosted/forgejo/scripts/start.sh) verifies the independent record, restored data and keys before writes. The [database check](../../../apps/selfhosted/forgejo/scripts/check.php) checks SQLite integrity, both pinned migration versions and required tables on a scratch copy with its WAL even without fixtures and compares the decrypted probe by checksum, without dispatching a workflow. Test an older snapshot with a newer, wrong key and require refusal, then repeat with the retained matching version. Retest a later snapshot after fixture removal.
3. In a separate clean client, verify the SSH fingerprint on loopback port 2222 against the independent record. Sign in at `http://127.0.0.1:3000/`. For a drill, verify the issue and download the attachment. For an ordinary restore use independently recorded data from that snapshot. Clone over loopback HTTP using an interactive credential prompt, run `git fsck --full` and compare `git ls-remote --refs origin`. Fetch LFS data with an empty object cache and compare the actual file and attachment checksums. Confirm Actions, cron and deliveries stay inactive. Never point a production runner at the copy.
4. Stop the forward. Confirm the drill namespace UID and binding, delete only its verifier pod and temporary Secret, then remove its ConfigMaps, claim and namespace. Verify the retained PV and dataset GUID against the drill record before reclaiming those exact resources. Remove temporary key files and client data. Keep the independent records, original storage and backups.

### Hold and replace production data

1. Save the active revision, storage and registration history. Stop new jobs and drain or cancel pending work. In a PR disable the [runner controller](../../../apps/selfhosted/forgejo-runner/values.yaml). Verify no poller returns and Git still works. In a second PR remove both client routes, the SSH DNSEndpoint and the Multus pod annotation, then disable the [server controller and Service](../../../apps/selfhosted/forgejo/values.yaml). Preserve `enabled: &running false`, select `private` mode and turn off both mail switches. Keep both app descriptors, configuration, secret references and the PVC. After two reconciliations verify the held revision, absence of writers including controller templates, and unchanged PVC UID, PV and handle. The [ApplicationSet](../../../argocd/appsets/apps.appset.yaml) can undo live edits.
2. Before a major upgrade, large import or relying on this sole remote, create a stopped backup with `v backup create "forgejo-held-$(date -u +%Y%m%d%H%M%S)" --from-schedule velero-daily --wait`. [Inspect the archive](#select-a-recovery-point). Require a completed backup and completed DataUpload with a snapshot from this hold and the recorded source binding, previous release and keys. A stale, failed, missing or mismatched backup blocks promotion. Stay held or return to the unchanged release. Promote a reviewed major only from the held revision on `master`, with sanitized backup evidence. Never bypass a schema refusal. Use a compatible release or restore matching data and keys.
3. For live replacement first verify a separate restore as above. Preserve the old PV, dataset and rollback snapshot. Before releasing the old claim, use a temporary Git-managed [deny sync window](https://argo-cd.readthedocs.io/en/stable/user-guide/sync_windows/) in the [selfhosted project](../../../argocd/projects/selfhosted.appproject.yaml) matching only application `forgejo`. Verify sync is blocked throughout the transfer and no sync is in progress. Otherwise Argo can recreate an empty PVC. Restore into the confirmed absent destination with the same selector and no namespace mapping. Require exactly one matching completed DataDownload and verify the actual binding and content independently. Remove the window only after verification, still under hold.
4. For a cold restore put the held revision on remote `master` before [handoff](#rehydrate-the-primary-and-hand-off). Follow the [cold lock and writer checks](#bootstrap-a-fresh-control-plane), destination checkpoints and [remote commit check](../../../ansible/roles/platform/tasks/verify_remote_revision.yml).

The [handoff](../../../ansible/roles/platform/tasks/release_root.yml)
acquires the [storage lock](../../../ansible/roles/platform/tasks/with_storage_lock.yml).
For first release, [start_gitops](../../../ansible/roles/platform/tasks/start_gitops.yml)
checks writers and claimless runner templates before and after storage
verification. On cold recovery the [committed-source check](../../../ansible/roles/platform/files/forgejo_hold.py)
checks the pinned renders, routes, modes, mail, PVC and credential mappings
from the captured Git revision. A moved remote, lost lock, Argo owner,
writer or missing hold stops release. Independently rule out off-cluster
pollers. A fresh site and an existing root are not cold handoffs. Keep both
applications held if any check is inconclusive.

### Resume Forgejo

On **both** live and cold replacements, recheck the destination binding and compare `.forgejo-identity` read-only with the independent record. Verify the [delivered keys](secrets-maintenance.md#forgejo-server-enrollment) against those exact versions. Never re-enroll a restore. Before any server start, enforce and test inbound and outbound isolation independently of the restored application. Withdrawing routes or declaring an unenforced NetworkPolicy is insufficient. If isolation is unavailable, stay stopped. Restore only the compatible server controller in private mode. Keep the Service, routes, LAN attachment, SSH alias and runner withdrawn. Verify data and SSH identity over a local port forward. If the production database changed, [reconcile restored access](secrets-maintenance.md#restored-forgejo-access), hooks and queues **before** permitting egress or reopening routes. Keep mail disabled and the runner last.

- The disposable K3s rehearsal restored both pre-enrollment and pre-rotation
  databases. The latter made a revoked registration valid again. Verify on
  loopback before opening access. The drill used an External Secrets test
  provider and a private Service. For a live hold, also verify an unrelated
  [Gateway route](../architecture/networking.md#private-git-access) before
  and after each transition. A working health URL alone does not establish
  correct runner registration or queue state.
- Inventory every runner eligible for the owner's repositories against the pre-maintenance revision and independent owner and UUID history. A backup can predate enrollment or revive a revoked identity. Stop on unknown registrations or uncertain history. Remove restored managed registrations. A retired or never commissioned runner must leave no eligible registration or poller.
- For a commissioned runner, create exactly one fresh owner registration and [replace both delivered fields](secrets-maintenance.md#forgejo-runner-credentials). Privately compare the delivered pair to the new registration. Require rejection of superseded credentials and only the new UUID eligible. Keep access closed on partial delivery or any mismatch. Rehearse both pre-enrollment and pre-revocation restores on disposable data. A routine hold with unchanged data reuses the registration.
- Restore normal serving, Service and routes on the primary alone with the LAN guard intact. Verify Git and unrelated Gateway traffic and review pending jobs. Restore the [LAN attachment](../apps/selfhosted/forgejo.md#direct-lan-ssh) separately, verify its SSH identity and ingress restrictions, then restore its alias. Resume the [commissioned runner](../apps/selfhosted/forgejo-runner.md) last. Require one disposable job to finish and both applications to reconcile. Remove test fixtures.

## Select a verified B2 generation

During pool loss or a B2-only drill, isolate the production endpoint from the recovery target. Use the known bucket and its scoped `backup_b2` application key from 1Password. Staging uses the B2 key. Retrieve the password for the selected repository when connecting Velero or Kopia. Preserve the selected mirror receipt and enrollment outside the recovery target. B2 lifecycle retention bounds how far back a complete generation remains available. Check download and scratch capacity for the selected prefixes.

1. With the B2 CLI authenticated using that same bucket key, run `b2 ls --versions --json "b2://$B2_BUCKET/mirror-control/"`. Select an `upload` of exactly `mirror-control/last-verified`. Record its `fileId` and B2 `uploadTimestamp` in milliseconds. Download that exact version with `b2 file download "b2id://$RECEIPT_ID" "$PRIVATE/receipt"`. Use `snapshot-created-unix` when available to assess the age of the source data. The marker’s own `verified-utc` field and a source file modification time can precede publication.
2. Convert the chosen server time to RFC 3339 UTC with milliseconds. Give the point-in-time read its own rclone remote, `history`, so a separate destination can accept writes. Supply the `history` and ordinary `replica` B2 remotes with the same bucket key. Configure `scratch` as an isolated, writable S3 endpoint reachable from the recovery cluster, or use a unique `recovery/<uuid>` prefix in the **same B2 bucket** with the existing key.

   ```sh
   ASOF=$(python3 -c 'from datetime import datetime, timezone; import sys; print(datetime.fromtimestamp(int(sys.argv[1]) / 1000, timezone.utc).isoformat(timespec="milliseconds"))' "$UPLOAD_MS")
   export RCLONE_CONFIG_HISTORY_TYPE=b2 RCLONE_CONFIG_HISTORY_VERSION_AT="$ASOF"
   export RCLONE_CONFIG_HISTORY_ACCOUNT="$RCLONE_CONFIG_REPLICA_ACCOUNT"
   export RCLONE_CONFIG_HISTORY_KEY="$RCLONE_CONFIG_REPLICA_KEY"
   SRC="history:$B2_BUCKET"
   rclone cat "$SRC/mirror-control/last-verified" > "$PRIVATE/receipt-asof"
   cmp "$PRIVATE/receipt" "$PRIVATE/receipt-asof"
   rclone cat "$SRC/mirror-control/enrollment" > "$PRIVATE/enrollment"
   test "$(shasum -a 256 "$PRIVATE/enrollment" | cut -d ' ' -f1)" = "$(awk '$1=="identity-sha256" {print $2}' "$PRIVATE/receipt")"
   ```

3. Set `DEST` to an empty scratch bucket root, for example `scratch:recovery`, or `replica:$B2_BUCKET/recovery/$RECOVERY_UUID`. For a full rebuild stage both prefixes as shown. For a PVC drill change the first line to `set -- velero`. For a workstation file use `set -- workstations`. Check every selected prefix, including catalogs and repository configuration, from the **same** point-in-time view. Preserve these staged bytes as the source for rehydration. If restore software will modify that staging area, use a second disposable copy or re-copy from the historical view before rehydration.

   ```sh
   set -- velero workstations
   for prefix in "$@"; do
     rclone copy "$SRC/$prefix" "$DEST/$prefix" --checksum --immutable || exit 1
     rclone check "$SRC/$prefix" "$DEST/$prefix" --download || exit 1
   done
   ```

The scratch BSL uses `ReadOnly` to disable backup creation and deletion. Velero can still write restore artifacts and Kopia can need repository writes. Direct those operations to the scratch location. Keep the production `velero/`, `workstations/` and `mirror-control/` prefixes intact. [B2 object-version timestamps](https://www.backblaze.com/apidocs/b2-list-file-versions) · [rclone historical B2 views](https://rclone.org/b2/#versions)

## Restore a workstation file from B2

Use the verified scratch copy of `workstations/` from the selected B2 generation. For same-bucket scratch, `WORKSTATION_PREFIX=recovery/$RECOVERY_UUID/workstations/`; for a separate scratch bucket use `workstations/`. Use its S3 endpoint as `host[:port]`, its region, and the same B2 bucket key for B2 scratch or the scratch gateway credentials for a local endpoint. Bind a local gateway's port forward to loopback. Keep the bucket private and use its bucket policy and application key for access. Use an independently verified digest of a known Documents file from the selected recovery point.

```sh
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY
export KOPIA_PASSWORD="$(op read 'op://Homelab/backup_workstations/repository_password')"
reader=$(mktemp -d "${PRIVATE:?}/reader.XXXXXXXX") || exit 1
export KOPIA_CONFIG_PATH="$reader/workstation.config" KOPIA_CACHE_DIRECTORY="$reader/cache"
export KOPIA_PERSIST_CREDENTIALS_ON_CONNECT=false
kopia repository connect s3 --readonly --endpoint="$S3_HOST" --region="$S3_REGION" \
  --bucket="$S3_BUCKET" --prefix="$WORKSTATION_PREFIX"
kopia snapshot list --all
kopia snapshot restore "$ROOT_OBJECT_ID/$DOCUMENT_RELATIVE_PATH" "$reader/recovered-file"
shasum -a 256 "$reader/recovered-file"
```

Use `--disable-tls` only for an explicitly local HTTP scratch endpoint. Select the root object ID for the correct host, path and snapshot time. Compare the digest and open the file. The separate configuration leaves the enrolled workstation’s writer configuration intact. [Kopia file restore](https://kopia.io/docs/reference/command-line/common/snapshot-restore/)

## Coordinate cold storage operations

On a replacement cluster, claim preparation, full-cluster restore and handoff all use the create-only `kube-system/platform-storage-lock`. A successful create owns that specific ConfigMap UID. Keep its UID in the private recovery directory. The isolated namespace drill above uses its own destination and does not take this cold-recovery lock.

After foundation, before installing the temporary recovery services or submitting a full-cluster restore, acquire the lock on the checked target:

```sh
RESTORE_LOCK_UID=$(k -n kube-system create configmap platform-storage-lock \
  --from-literal=operation=cold-restore --from-literal="holder=$(id -un)@$(hostname)" \
  -o jsonpath='{.metadata.uid}') && printf '%s\n' "$RESTORE_LOCK_UID" > "$PRIVATE/cold-restore.lock-uid"
```

Continue only after successful creation and recording of the UID. If a lock exists, inspect it with `k -n kube-system get configmap platform-storage-lock -o yaml`. Leave a running or unknown holder in control. A stopped operator process can leave a lock and temporary observer or claim probe behind. Confirm with its holder that the run ended, inspect outstanding Restores, DataDownloads and Pods, and allow CSI provisioning to settle. On a cluster without the Velero CRDs, check which APIs exist first. Preserve partial claims and datasets. Remove an abandoned observer or probe only after confirming its identity and role.

Use this function in the repository shell to release only the inspected lock UID. An API conflict means a different operation owns the name. If recovering an abandoned lock, use its independently checked current UID. Its age alone cannot establish that the holder finished.

```sh
release_storage_lock() {
  .venv/bin/python - "${KUBECONFIG:?}" "${KUBE_CONTEXT:?}" "${1:?expected lock UID}" <<'PYTHON'
import sys
from kubernetes import client, config

path, context, uid = sys.argv[1:]
with config.new_client_from_config(config_file=path, context=context) as api:
    client.CoreV1Api(api).delete_namespaced_config_map(
        "platform-storage-lock", "kube-system",
        body=client.V1DeleteOptions(preconditions=client.V1Preconditions(uid=uid)),
    )
PYTHON
}
```

Keep the restore lock through transfers, content verification, checkpointing and recovery service shutdown. On interruption, resume under its recorded UID after checking ownership, or finish the abandoned-run procedure before another operation starts. Other restore clients must follow the same locking protocol to coordinate with Ansible.

## Bootstrap a fresh control plane

Before isolation, prepare `task deps` for the verified recovery revision and
retain its virtualenv, including `.venv/bin/jsonnet`, on the recovery workstation.
Use that checkout or its verified clean export. The commands below render only
the named ConfigMaps offline and verify the full batch before use. Choose a
fresh directory under `$PRIVATE` on each attempt. Stop on any failure. Never
reuse partial output or apply a whole application directory. The renderer
publishes the whole private directory with an atomic, no-overwrite rename.
Use a local macOS or Linux filesystem supporting that operation. After an
interruption, start again with another new destination.

1. Isolate the original node, disks, production endpoints and any competing writers. Use the saved Talos identity and physical recovery inventory with 1Password access. Check the physical system disk and pool/member identities. On new media, prepare the required datasets and enroll the new GUIDs. On surviving media, verify the existing GUIDs and preserve its held snapshots. Follow the [Talos bootstrap and ZFS release procedure](../architecture/talos-bootstrap.md#identify-the-node) and [storage layout](../architecture/storage.md). CSIs and Velero cannot reconstruct shared media, dump contents or a lost backup store dataset.
2. On fresh etcd, `task cluster:create` issues the recovery kubeconfig. Use it with the [cluster CLI commands](#select-a-recovery-point) to verify the target node. Run `task platform:foundation` after releasing the verified ZFS pool and rebooting. It installs Argo CD itself and the storage, network and secret foundations. Confirm that the CSI controller, node plugin and snapshot APIs are ready. Acquire the [cold-recovery lock](#coordinate-cold-storage-operations), then verify the absence of `argocd/root`, application writers and the expected destination PVCs while holding it. Velero creates fresh claims during restore. The explicit empty-site `platform:claims` procedure is reserved for a new installation.

3. Set `S3_BUCKET`, `S3_URL`, `S3_REGION` and `S3_PREFIX` to the tested scratch location. Both the node agent and operator need to reach it. A scratch gateway uses its own local S3 credentials and `S3_PREFIX=velero`. For same-bucket B2 scratch use the actual regional S3 URL, current B2 key and `S3_PREFIX=recovery/$RECOVERY_UUID/velero`. Prepare a mode-0600 AWS shared-credentials file at `$PRIVATE/cloud` containing a `[default]` profile for that endpoint. Retrieve the original repository password directly into its own private file. Never use a fresh password for a recovery installation.

   ```sh
   app=apps/backup-system/velero
   batch=$(mktemp -d "${PRIVATE:?}/velero.XXXXXXXX") || exit 1
   .venv/bin/python -m validation.configmaps --recovery velero --output "$batch/maps" || exit 1
   k apply -f argocd/namespaces/backup-system.namespace.yaml
   op read --no-newline 'op://Homelab/backup_velero/repository_password' > "$PRIVATE/repository-password"
   k -n backup-system create secret generic velero-s3-credentials --from-file=cloud="$PRIVATE/cloud"
   k -n backup-system create secret generic velero-repo-credentials --from-file=repository-password="$PRIVATE/repository-password"
   v install --crds-only --dry-run -o yaml > "$PRIVATE/velero-crds.yaml"
   k apply --server-side -f "$PRIVATE/velero-crds.yaml"
   k wait --for=condition=Established --timeout=2m -f "$PRIVATE/velero-crds.yaml"
   k apply -f "$batch/maps/velero-node-agent.configmap.json" \
     -f "$batch/maps/velero-appdata-policy.configmap.json" \
     -f "$app/manifests/velero-zfs.volumesnapshotclass.yaml" || exit 1
   chart_version=$( .venv/bin/python -c 'import sys,yaml; print(yaml.safe_load(open(sys.argv[1]))["chart"]["version"])' "$app/app.yaml")
   helm template velero velero --repo https://vmware-tanzu.github.io/helm-charts \
     --version "$chart_version" -n backup-system -f "$app/values.yaml" -f "$app/recovery-values.yaml" \
     --set-string "configuration.backupStorageLocation[0].bucket=$S3_BUCKET" \
     --set-string "configuration.backupStorageLocation[0].prefix=$S3_PREFIX" \
     --set-string "configuration.backupStorageLocation[0].config.s3Url=$S3_URL" \
     --set-string "configuration.backupStorageLocation[0].config.region=$S3_REGION" > "$PRIVATE/velero.yaml"
   k apply --server-side -f "$PRIVATE/velero.yaml"
   k -n backup-system rollout status deployment/velero
   k -n backup-system rollout status daemonset/node-agent
   k -n backup-system wait --for=jsonpath='{.status.phase}'=Available --timeout=5m backupstoragelocation/homelab
   k -n backup-system get schedules
   v backup get
   ```

4. Confirm there are no schedules and that the selected backup has synchronized from scratch. [Inspect the archive](#select-a-recovery-point) to identify the expected claims. Immediately before submitting the restore, confirm the recorded lock UID is still current, the root and writers are absent, and every destination claim from the archive is still absent. Run `v restore create "$RESTORE" --from-backup "$BACKUP"` into the original four namespaces on this empty target. Wait for `Completed`, read `v restore describe "$RESTORE" --details`, and inspect every `DataDownload` selected by `velero.io/restore-name=$RESTORE`. Require exactly the expected claim set, each transfer completed and each target binding ready. A retry against partly restored claims can skip them. Preserve the failed attempt and retry only into independently verified empty targets. [Velero data movement](https://velero.io/docs/v1.19/csi-snapshot-data-movement/)

## Verify and release writers

Before a cold first release, [freeze all writers to master](../architecture/gitops-delivery.md#forgejo-during-cold-recovery)
and verify the full held commit ID. Include it as a top-level string
`frozen_master_sha` alongside `pool_guid` and `claims` in the private
recovery file. Keep the freeze until the root and every selfhosted child
report that revision and both Forgejo holds are confirmed. If it breaks,
stop release and inspect for writes even if the root already exists.

- For every restored claim, walk the destination PVC UID and `.spec.volumeName` to the PV `claimRef` UID, `zfs.csi.openebs.io` `volumeHandle`, Ready OpenEBS `ZFSVolume`, and native `dpool/k8s/<handle>`. Record the current dataset GUID. The mover can bind a volume whose handle differs from `pvc-<destination UID>`. Confirm `Retain`, pool, node, ownership and mount permissions. Verify file checksums against an independent known-good manifest or a separately restored read-only reference of the same snapshot. Record one proof for each destination.
- Test Atuin as above; open a scratch copy of the Paperless database, check SQLite integrity and read a known document plus its original file under `media`; start an isolated VictoriaMetrics instance against a writable clone of its data directory and query a known series across the backup timestamp’s preceding time window. Use application versions from Git, isolate external integrations and keep checks off production endpoints. Stop all verifiers before checkpointing. [Paperless mounts](../../../apps/selfhosted/paperless/values.yaml) · [VictoriaMetrics storage](../../../apps/platform-system/victoria-metrics/values.yaml)
- Keep Grafana stopped until the entire [`grafana-appdata` claim](../../../apps/platform-system/grafana/values.yaml) is restored. Copy its `data/` directory to private writable scratch, keeping `grafana.db` and any `grafana.db-wal` together. On the copy, require `PRAGMA integrity_check` to return `ok` and verify a known record from before the snapshot, such as a named operator account. An integrity check alone can miss [committed data left in the WAL](https://sqlite.org/wal.html#the_wal_file).
- Start Grafana against the restored database with the current provisioning files and notification egress blocked. Compare the UIDs returned by `GET /api/v1/provisioning/alert-rules` with the rules in the [Git configuration](../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.jsonnet). For an unexpected file-provisioned rule, confirm it is obsolete, add its UID and organization to a temporary `deleteRules` file, then restart Grafana or reload alert provisioning. Recheck the UIDs on the database that will serve production before enabling delivery. [Grafana file provisioning](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/)
- On the verified pool, take a fresh **destination** snapshot for every claim and hold it with `zfs hold home-ops-recovery "$dataset@$snap"`. Record decimal-string pool, dataset and snapshot GUIDs with `zpool get -Hp -o value guid dpool` and `zfs get -Hp -o value guid`. Retain the snapshot name, actual CSI handle and new PVC UID. Handoff requires the exact `home-ops-recovery` hold on the recorded snapshot and zero `written@<snapshot>`. For an older checkpoint with another hold, recheck the independent content evidence, dataset and snapshot GUIDs, and zero writes, then add `home-ops-recovery` to that same snapshot while preserving its existing holds. If the evidence or identity cannot be verified, repeat the content checks and take a new checkpoint. In a mode-0600 JSON file, record the top-level `pool_guid` and a `claims` array. Each manually verified entry has `namespace`, `name`, `uid`, `handle`, `dataset_guid`, `snapshot`, `snapshot_guid` and `verification: "retained-checksum"`. Supply the actual handle whenever it differs from `pvc-<uid>`. Keep the backup/restore IDs, per-PVC transfer results and independent content checks alongside that file. [Handoff evidence](../../../ansible/roles/platform/filter_plugins/storage.py) · [Native checkpoint validation](../../../ansible/roles/platform/templates/storage-check.yml.j2)
- Before handing first control to Argo, verify `media/media` is bound to the intended retained media PV, verify native `dpool/media` and `dpool/dump` mounts and their contents, and record a policy for any lost shared files. Recover them independently or keep their consumers fenced until their owner accepts an empty replacement. Fresh etcd also loses the Tailscale router's runtime state Secret. Arrange LAN access for recovery, then after handoff use its dedicated OAuth client to re-enroll and confirm the new node, advertised routes and tailnet approval. [Shared storage](../architecture/storage.md) · [Tailscale router](../apps/platform-system/tailscale-router.md)

## Rehydrate the primary and hand off

1. Keep schedules, maintenance and workstation writers stopped throughout rehydration. Before starting the gateway, verify the host and kubelet see the intended `dpool/backups` ZFS mount on the enrolled pool. Record the observed pool GUID in `ZFS_POOL_GUID` and replacement dataset GUID in `DEST_DATASET_GUID`. Preserve a surviving primary intact and stage recovery on isolated media. Proceed only on an identified replacement or the same isolated destination recorded for this recovery. The gateway's init container can write bucket directories and policy as soon as the Deployment starts.

   Apply the static storage objects and local ExternalSecrets. Verify the Bound PVC's UID matches the PV claim reference, its local path and node match the verified mount, and the CSI marker matches this boot before deploying the gateway. [Storage layout](../architecture/storage.md) · [Gateway mount and initialization checks](../../../apps/backup-system/backup-store/manifests/backup-store-scripts.configmap.jsonnet)

   ```sh
   store=apps/backup-system/backup-store
   batch=$(mktemp -d "${PRIVATE:?}/gateway.XXXXXXXX") || exit 1
   .venv/bin/python -m validation.configmaps --recovery backup-store --output "$batch/maps" || exit 1
   k apply -f "$store/manifests/backup-store.persistentvolume.yaml" \
     -f "$store/manifests/backup-store.persistentvolumeclaim.yaml" \
     -f "$batch/maps/backup-store-scripts.configmap.json" \
     -f "$store/manifests/backup-store-admin.externalsecret.yaml" \
     -f "$store/manifests/backup-store-clients.externalsecret.yaml" || exit 1
   k -n backup-system get pvc backup-store -o yaml
   k get pv backup-store -o yaml
   ```

   After verification, start only the private Deployment, ServiceAccount and Service. Keep the route and CronJobs absent.

   ```sh
   store_version=$(.venv/bin/python -c 'import sys,yaml; print(yaml.safe_load(open(sys.argv[1]))["chart"]["version"])' "$store/app.yaml")
   helm template backup-store oci://ghcr.io/bjw-s-labs/helm/app-template --version "$store_version" \
     -n backup-system -f "$store/values.yaml" > "$PRIVATE/store.yaml"
   .venv/bin/python -c 'import sys,yaml; docs=[d for d in yaml.safe_load_all(sys.stdin) if d and d["kind"] in ("ServiceAccount","Service","Deployment") and d["metadata"]["name"]=="backup-store"]; assert len(docs)==3; print(yaml.safe_dump_all(docs))' \
     < "$PRIVATE/store.yaml" > "$PRIVATE/gateway-only.yaml"
   k -n backup-system apply -f "$PRIVATE/gateway-only.yaml"
   k -n backup-system rollout status deployment/backup-store
   ```

2. In a second terminal, set the verified recovery kubeconfig and context and run just the loopback port forward. Wait for it to report that it is listening.

   ```sh
   kubectl --kubeconfig "${KUBECONFIG:?}" --context "${KUBE_CONTEXT:?}" -n backup-system \
     port-forward --address 127.0.0.1 svc/backup-store 19080:8080
   ```

   Run all checks and copies in the original recovery shell, which holds the receipt-pinned `history` remote, `SRC` and `PRIVATE`. Configure the rclone S3 remotes `primary-velero` and `primary-workstations` with their respective gateway credentials, region `us-east-1` and path-style access at `http://127.0.0.1:19080`. List both destination prefixes before writing to either. With a trailing slash and S3 directory markers disabled, a successful empty listing identifies a fresh prefix. Any listing error stops the recovery. Keep the private target record across retries. A retry requires the same receipt and physical destination, plus a byte-for-byte match for every already-copied object against that historical view.

   ```sh
   [ "${SRC:?}" = "history:${B2_BUCKET:?}" ] || exit 1
   [ "${RCLONE_CONFIG_HISTORY_VERSION_AT:?}" = "${ASOF:?}" ] || exit 1
   record="${PRIVATE:?}/rehydration-target"
   target="${RECEIPT_ID:?} ${ZFS_POOL_GUID:?} ${DEST_DATASET_GUID:?}"
   if [ -e "$record" ]; then
     [ "$(cat "$record")" = "$target" ] || exit 1
   fi
   for prefix in velero workstations; do
     dst="primary-$prefix:backups/$prefix/"
     rclone lsf "$dst" --s3-no-check-bucket --s3-directory-markers=false > "$PRIVATE/existing-$prefix" || exit 1
     if [ -s "$PRIVATE/existing-$prefix" ]; then
       [ -f "$record" ] || exit 1
       rclone check "$dst" "${SRC:?}/$prefix" --one-way --download --s3-no-check-bucket || exit 1
     fi
   done
   if [ ! -e "$record" ]; then
     (set -C; printf '%s\n' "$target" > "$record") || exit 1
   fi
   for prefix in velero workstations; do
     dst="primary-$prefix:backups/$prefix/"
     rclone copy "$SRC/$prefix" "$dst" --s3-no-check-bucket --ignore-existing || exit 1
     rclone check "$SRC/$prefix" "$dst" --s3-no-check-bucket --download || exit 1
   done
   ```

   Confirm all five repository markers, the selected backup, and the known workstation snapshot and file. Verify the new dataset's enrollment against the same B2 bucket using the [store procedure](../apps/backup-system/backup-store.md). Preserve earlier receipts. A restore to an earlier B2 generation can leave newer keys in the live B2 prefixes. Reconcile the intended primary generation with the current replica under operator review before resuming the outbound mirror; its replacement-identity check requires equality before overwriting cloud data.

3. Close the port forward and remove the temporary gateway Deployment, then wait for its pods to terminate. Retain the verified PV, claim and dataset. The writer gate examines controller templates as well as running pods, so scaling a deployment to zero is insufficient when it mounts protected storage. Confirm there are no live or scheduled producers or test workloads with writable mounts. Stop the recovery Velero deployment and node agent once transfers finish. Remove only the two manually created scratch credential Secrets before the normal ExternalSecrets take ownership and confirm GitOps will set `homelab` to the verified local store. Release the cold-restore lock with `release_storage_lock "$(cat "$PRIVATE/cold-restore.lock-uid")"` and require success. Handoff acquires its own lock and rechecks the writer fence and storage evidence. Set `PLATFORM_RECOVERY_FILE` to the absolute private evidence path and run `PLATFORM_HANDOFF_CONFIRM=true task platform:handoff`. Observe Argo reconciliation, both Velero workloads, local BSL availability, application checks, a complete new local backup, and a checked B2 mirror. For a drill, record results and release only the identified scratch resources after checking the relevant `Retain` handles.

## Sources

- [KubeVirt paused start](https://github.com/kubevirt/kubevirt/blob/v1.10.0/pkg/virtctl/vm/start.go) and [unpause commands](https://kubevirt.io/user-guide/user_workloads/lifecycle/#pausing-and-unpausing-a-virtual-machine) for controlling early boot
- [Hermes disconnected boot drill](https://github.com/edgard/home-ops/pull/685) for the isolation and SSH checks
- [Forgejo recovery verifier](../../../apps/selfhosted/forgejo/recovery/verifier.pod.yaml)
- [Platform foundation](../../../ansible/roles/platform/tasks/bootstrap.yml) and [handoff storage checks](../../../ansible/roles/platform/tasks/verify_storage.yml)
- [Production chart values](../../../apps/backup-system/velero/values.yaml) and [recovery overlay](../../../apps/backup-system/velero/recovery-values.yaml)
- [Backup filters](../../../apps/backup-system/velero/manifests/velero-appdata-policy.configmap.jsonnet)
- [B2 key mapping](../../../apps/backup-system/backup-store/manifests/backup-store-b2.externalsecret.yaml)

## Related pages

- [Velero](../apps/backup-system/velero.md)
- [Backup and recovery](../architecture/backup-recovery.md)
