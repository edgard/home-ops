# Tasks

## 1. Prepare the implementation PR

- [x] 1.1 Change only `spec.resources.requests.storage` in `apps/selfhosted/hindsight/manifests/hindsight-db.persistentvolumeclaim.yaml` from 32Gi to 128Gi. Verify the rendered diff preserves labels, class, access mode, grant PVC and workloads.
- [x] 1.2 Update `docs/wiki/apps/selfhosted/hindsight.md` and `docs/wiki/architecture/storage.md` for snapshot-aware sizing and forward-only recovery. Review `docs/wiki/apps/kube-system/storage-maintenance.md`, `docs/wiki/apps/kube-system/zfs-localpv.md` and `docs/wiki/operations/velero-recovery.md` against sources. Record the revision and any due monthly review in `docs/wiki/log.md` and list pages in the PR’s Wiki review.
- [x] 1.3 Run `task fmt`, `task test -- validation/test_wiki.py` and `task check` before committing. Verify clean results and review the diff and working tree including ignored artifacts.

## 2. Verify before merge

- [x] 2.1 Confirm expansion support and pool headroom. Record both PVC UIDs and bindings, DB dataset identity, quota, snapshot usage, free space and pod identities.
- [x] 2.2 Verify retained snapshots and completed Velero DataUploads by UID for both claims. Confirm the DB recovery selector excludes the grant.
- [x] 2.3 Require a successful server-side dry run against the bound DB PVC with only the size changing. Hold merge on rejection, unexpected differences or uncertain preconditions.

## 3. Verify after GitOps reconciliation

- [ ] 3.1 Capture a read-only aggregate queue baseline as soon as the DB is available. Confirm Argo CD Synced and Healthy, unchanged bindings and pods, 128Gi PVC/PV capacity and ZFS quota, increased mounted free space and no pending resize. Recheck retained recovery points.
- [ ] 3.2 Verify PostgreSQL readiness, successful writes from normal activity, API health and authenticated recall without inspecting private content. Compare aggregate operation, worker and queue counts over time to confirm eligible work advances without new storage errors. Keep checks read-only and never replay work.
- [ ] 3.3 If verification fails, hold further changes and document unresolved checks. Confirm the expanded request stays in place without shrink, data deletion, grant changes or queue manipulation.
