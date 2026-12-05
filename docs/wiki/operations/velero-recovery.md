# Restore application PVCs with Velero

Purpose: Recover an application into an isolated namespace or release a rebuilt cluster after its PVCs have been restored and verified.
Status: current. Reviewed against: `a1fd3d90` and this revision.

## Select a recovery point

Use the Velero CLI release pinned in the [application metadata](../../../apps/backup-system/velero/app.yaml). Start with an explicit target kubeconfig, context and owner-private work directory. All commands below run from the repository root. Set `BACKUP` to the chosen completed backup name.

```sh
umask 077
PRIVATE=$(mktemp -d)
export KUBECONFIG KUBE_CONTEXT
k() { kubectl --kubeconfig "${KUBECONFIG:?}" --context "${KUBE_CONTEXT:?}" "$@"; }
v() { velero --kubeconfig "${KUBECONFIG:?}" --kubecontext "${KUBE_CONTEXT:?}" -n backup-system "$@"; }
k get nodes -o wide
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

## Select a verified B2 generation

During pool loss or a B2-only drill, isolate the production endpoint from the recovery target. Use the single bucket-scoped `backup_b2` application key, the original Velero repository password, and the known bucket from 1Password. Preserve the selected mirror receipt and enrollment outside the recovery target. B2 lifecycle retention bounds how far back a complete generation remains available. Check download and local scratch capacity before staging both prefixes.

1. With the B2 CLI authenticated using that same bucket key, run `b2 ls --versions --json "b2://$B2_BUCKET/mirror-control/"`. Select an `upload` of exactly `mirror-control/last-verified`. Record its `fileId` and B2 `uploadTimestamp` in milliseconds. Download that exact version with `b2 file download "b2id://$RECEIPT_ID" "$PRIVATE/receipt"`. The marker’s own `verified-utc` field and a source file modification time can precede publication.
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

3. Set `DEST` to an empty scratch bucket root, for example `scratch:recovery`, or `replica:$B2_BUCKET/recovery/$RECOVERY_UUID`. For a full rebuild stage `velero` and `workstations`. An isolated PVC drill needs only `velero`. Check every selected prefix, including catalogs and repository configuration, from the **same** point-in-time view. Preserve these staged bytes as the source for rehydration. If restore software will modify that staging area, use a second disposable copy or re-copy from the historical view before rehydration.

   ```sh
   for prefix in velero workstations; do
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
export KOPIA_CONFIG_PATH="$PRIVATE/workstation.config"
kopia repository connect s3 --readonly --endpoint="$S3_HOST" --region="$S3_REGION" \
  --bucket="$S3_BUCKET" --prefix="$WORKSTATION_PREFIX"
kopia snapshot list --all
kopia snapshot restore "$ROOT_OBJECT_ID/$DOCUMENT_RELATIVE_PATH" "$PRIVATE/recovered-file"
shasum -a 256 "$PRIVATE/recovered-file"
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

1. Isolate the original node, disks, production endpoints and any competing writers. Use the independently saved Talos identity, recovery kubeconfig and 1Password access. Check the physical system disk and pool/member identities. On new media, prepare the required datasets and enroll the new GUIDs. On surviving media, verify the existing GUIDs and preserve its held snapshots. Follow the [Talos bootstrap and ZFS release procedure](../architecture/talos-bootstrap.md#identify-the-node) and [storage layout](../architecture/storage.md). CSIs and Velero cannot reconstruct shared media, dump contents or a lost backup store dataset.
2. Run `task platform:foundation` after releasing the verified ZFS pool and rebooting. It installs Argo CD itself and the storage, network and secret foundations. Confirm that `argocd/root`, application writers and expected app PVCs are absent, and the CSI controller, node plugin and snapshot APIs are ready. After these checks, acquire the [cold-recovery lock](#coordinate-cold-storage-operations). Velero creates fresh claims during restore. The explicit empty-site `platform:claims` procedure is reserved for a new installation.

3. Set `S3_BUCKET`, `S3_URL`, `S3_REGION` and `S3_PREFIX` to the tested scratch location. Both the node agent and operator need to reach it. A scratch gateway uses its own local S3 credentials and `S3_PREFIX=velero`. For same-bucket B2 scratch use the actual regional S3 URL, current B2 key and `S3_PREFIX=recovery/$RECOVERY_UUID/velero`. Prepare a mode-0600 AWS shared-credentials file at `$PRIVATE/cloud` containing a `[default]` profile for that endpoint. Retrieve the original repository password directly into its own private file. Never use a fresh password for a recovery installation.

   ```sh
   app=apps/backup-system/velero
   k apply -f argocd/namespaces/backup-system.namespace.yaml
   op read --no-newline 'op://Homelab/backup_velero/repository_password' > "$PRIVATE/repository-password"
   k -n backup-system create secret generic velero-s3-credentials --from-file=cloud="$PRIVATE/cloud"
   k -n backup-system create secret generic velero-repo-credentials --from-file=repository-password="$PRIVATE/repository-password"
   v install --crds-only --dry-run -o yaml > "$PRIVATE/velero-crds.yaml"
   k apply --server-side -f "$PRIVATE/velero-crds.yaml"
   k wait --for=condition=Established --timeout=2m -f "$PRIVATE/velero-crds.yaml"
   k apply -f "$app/manifests/velero-node-agent.configmap.yaml" \
     -f "$app/manifests/velero-appdata-policy.configmap.yaml" \
     -f "$app/manifests/velero-zfs.volumesnapshotclass.yaml"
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

4. Confirm there are no schedules and that the selected backup has synchronized from scratch. Run `v restore create "$RESTORE" --from-backup "$BACKUP"` into the original four namespaces on this empty target. Wait for `Completed`, read `v restore describe "$RESTORE" --details`, and inspect every `DataDownload` selected by `velero.io/restore-name=$RESTORE`. Require exactly the expected claim set, each transfer completed and each target binding ready. A retry against partly restored claims can skip them. Preserve the failed attempt and retry only into independently verified empty targets. [Velero data movement](https://velero.io/docs/v1.19/csi-snapshot-data-movement/)

## Verify and release writers

- For every restored claim, walk the destination PVC UID and `.spec.volumeName` to the PV `claimRef` UID, `zfs.csi.openebs.io` `volumeHandle`, Ready OpenEBS `ZFSVolume`, and native `dpool/k8s/<handle>`. Record the current dataset GUID. The mover can bind a volume whose handle differs from `pvc-<destination UID>`. Confirm `Retain`, pool, node, ownership and mount permissions. Verify file checksums against an independent known-good manifest or a separately restored read-only reference of the same snapshot. Record one proof for each destination.
- Test Atuin as above; open a scratch copy of the Paperless database, check SQLite integrity and read a known document plus its original file under `media`; start an isolated VictoriaMetrics instance against a writable clone of its data directory and query a known series across the backup timestamp’s preceding time window. Use application versions from Git, isolate external integrations and keep checks off production endpoints. Stop all verifiers before checkpointing. [Paperless mounts](../../../apps/selfhosted/paperless/values.yaml) · [VictoriaMetrics storage](../../../apps/platform-system/victoria-metrics/values.yaml)
- For Grafana, start the restored database with the current provisioning files and notification egress blocked. Compare the UIDs returned by `GET /api/v1/provisioning/alert-rules` with the rules in the [Git configuration](../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.yaml). For an unexpected file-provisioned rule, confirm it is obsolete, add its UID and organization to a temporary `deleteRules` file, then restart Grafana or reload alert provisioning. Recheck the UIDs on the database that will serve production before enabling delivery. [Grafana file provisioning](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/)
- On the verified pool, take a fresh **destination** snapshot for every claim and hold it with `zfs hold home-ops-recovery "$dataset@$snap"`. Record decimal-string pool, dataset and snapshot GUIDs with `zpool get -Hp -o value guid dpool` and `zfs get -Hp -o value guid`. Retain the snapshot name, actual CSI handle and new PVC UID. Handoff requires the exact `home-ops-recovery` hold on the recorded snapshot and zero `written@<snapshot>`. For an older checkpoint with another hold, recheck the independent content evidence, dataset and snapshot GUIDs, and zero writes, then add `home-ops-recovery` to that same snapshot while preserving its existing holds. If the evidence or identity cannot be verified, repeat the content checks and take a new checkpoint. In a mode-0600 JSON file, record the top-level `pool_guid` and a `claims` array. Each manually verified entry has `namespace`, `name`, `uid`, `handle`, `dataset_guid`, `snapshot`, `snapshot_guid` and `verification: "retained-checksum"`. Supply the actual handle whenever it differs from `pvc-<uid>`. Keep the backup/restore IDs, per-PVC transfer results and independent content checks alongside that file. [Handoff evidence](../../../ansible/roles/platform/filter_plugins/storage.py) · [Native checkpoint validation](../../../ansible/roles/platform/templates/storage-check.yml.j2)
- Before handing first control to Argo, verify `media/media` is bound to the intended retained media PV, verify native `dpool/media` and `dpool/dump` mounts and their contents, and record a policy for any lost shared files. Recover them independently or keep their consumers fenced until their owner accepts an empty replacement. Fresh etcd also loses the Tailscale router's runtime state Secret. Arrange LAN access for recovery, then after handoff use its 1Password auth key to re-enroll and confirm the new node, advertised routes and tailnet approval. [Shared storage](../architecture/storage.md) · [Tailscale router](../apps/platform-system/tailscale-router.md)

## Rehydrate the primary and hand off

1. Keep all backup schedules, mirror and maintenance jobs, and workstation writers stopped. On a replacement `dpool/backups` mount, start only the private VersityGW Deployment, Service and ServiceAccount before handoff. Apply the store's static PV, PVC, scripts ConfigMap and two **local** ExternalSecrets (`backup-store-admin`, `backup-store-clients`). Render its pinned Helm chart with the store's values and apply **only** the `backup-store` Deployment, ServiceAccount and ClusterIP Service. Keep the HTTPRoute and all CronJobs absent. Verify the matched pool and dataset GUID, boot marker and `backup-store` PV binding. Use a loopback port forward for operator access.

   ```sh
   store=apps/backup-system/backup-store
   for object in backup-store.persistentvolume backup-store.persistentvolumeclaim \
     backup-store-scripts.configmap backup-store-admin.externalsecret backup-store-clients.externalsecret; do
     k apply -f "$store/manifests/$object.yaml" || exit 1
   done
   store_version=$(.venv/bin/python -c 'import sys,yaml; print(yaml.safe_load(open(sys.argv[1]))["chart"]["version"])' "$store/app.yaml")
   helm template backup-store oci://ghcr.io/bjw-s-labs/helm/app-template --version "$store_version" \
     -n backup-system -f "$store/values.yaml" > "$PRIVATE/store.yaml"
   .venv/bin/python -c 'import sys,yaml; docs=[d for d in yaml.safe_load_all(sys.stdin) if d and d["kind"] in ("ServiceAccount","Service","Deployment") and d["metadata"]["name"]=="backup-store"]; assert len(docs)==3; print(yaml.safe_dump_all(docs))' \
     < "$PRIVATE/store.yaml" > "$PRIVATE/gateway-only.yaml"
   k -n backup-system apply -f "$PRIVATE/gateway-only.yaml"
   k -n backup-system rollout status deployment/backup-store
   k -n backup-system port-forward --address 127.0.0.1 svc/backup-store 19080:8080
   ```

2. In a separate shell, configure S3 remotes `primary-velero` and `primary-workstations` for `http://127.0.0.1:19080`, `us-east-1`, path-style access and their corresponding local prefix credentials. Use the `history` remote already fixed to the selected B2 receipt. Rehydrate through the replacement gateway's S3 API so it recreates its POSIX object metadata. Keep the trailing slash on the empty destination prefix so rclone treats it as a directory.

   ```sh
   for prefix in velero workstations; do
     dst="primary-$prefix:backups/$prefix/"
     rclone copy "$SRC/$prefix" "$dst" --s3-no-check-bucket --immutable || exit 1
     rclone check "$SRC/$prefix" "$dst" --s3-no-check-bucket --download || exit 1
   done
   ```

   Confirm all five repository markers, the selected backup, and the known workstation snapshot and file. Verify the new dataset's enrollment against the same B2 bucket using the [store procedure](../apps/backup-system/backup-store.md). Preserve earlier receipts. If a surviving local store is newer than the selected view, keep it intact and stage this recovery on isolated media. A restore to an earlier B2 generation can leave newer keys in the live B2 prefixes. Reconcile the intended primary generation with the current replica under operator review before resuming the outbound mirror; its replacement-identity check requires equality before overwriting cloud data.

3. Close the port forward and remove the temporary gateway Deployment, then wait for its pods to terminate. Retain the verified PV, claim and dataset. The writer gate examines controller templates as well as running pods, so scaling a deployment to zero is insufficient when it mounts protected storage. Confirm there are no live or scheduled producers or test workloads with writable mounts. Stop the recovery Velero deployment and node agent once transfers finish. Remove only the two manually created scratch credential Secrets before the normal ExternalSecrets take ownership and confirm GitOps will set `homelab` to the verified local store. Release the cold-restore lock with `release_storage_lock "$(cat "$PRIVATE/cold-restore.lock-uid")"` and require success. Handoff acquires its own lock and rechecks the writer fence and storage evidence. Set `PLATFORM_RECOVERY_FILE` to the absolute private evidence path and run `PLATFORM_HANDOFF_CONFIRM=true task platform:handoff`. Observe Argo reconciliation, both Velero workloads, local BSL availability, application checks, a complete new local backup, and a checked B2 mirror. For a drill, record results and release only the identified scratch resources after checking the relevant `Retain` handles.

## Sources

- [Platform foundation](../../../ansible/roles/platform/tasks/bootstrap.yml) and [handoff storage checks](../../../ansible/roles/platform/tasks/verify_storage.yml)
- [Production chart values](../../../apps/backup-system/velero/values.yaml) and [recovery overlay](../../../apps/backup-system/velero/recovery-values.yaml)
- [Backup filters](../../../apps/backup-system/velero/manifests/velero-appdata-policy.configmap.yaml)
- [B2 key mapping](../../../apps/backup-system/backup-store/manifests/backup-store-b2.externalsecret.yaml)

## Related pages

- [Velero](../apps/backup-system/velero.md)
- [Backup and recovery](../architecture/backup-recovery.md)
