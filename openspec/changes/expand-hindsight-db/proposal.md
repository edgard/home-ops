# Proposal

## Why

PostgreSQL data, WAL and blocks retained by hourly snapshots share the ZFS dataset quota. Sizing the claim for live data alone leaves too little room for writes as snapshots accumulate.

## What Changes

- Expand the bound `selfhosted/hindsight-db` PVC in place from 32Gi to 128Gi.
- Preserve recovery points, the separate provider grant, running workloads and queued operations. Verify usable space and processing after expansion.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hindsight` gains a database capacity requirement covering snapshot headroom and safe in-place expansion.

## Impact

Only the storage request in `apps/selfhosted/hindsight/manifests/hindsight-db.persistentvolumeclaim.yaml` changes at deployment. Document sizing and recovery in the wiki. Storage class, retention, backup selection and API behavior stay unchanged.
