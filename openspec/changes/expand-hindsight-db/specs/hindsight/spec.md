## ADDED Requirements

### Requirement: Database capacity and continuity

Hindsight SHALL request 128Gi for `selfhosted/hindsight-db` to accommodate PostgreSQL data, WAL and hourly snapshots under the ZFS quota. Expansion SHALL preserve the existing binding, recovery points, provider grant, workloads and queue.

#### Scenario: In-place expansion

- **WHEN** the bound 32Gi claim expands to 128Gi
- **THEN** the same PVC, PV and dataset report the expanded capacity with writable space available after snapshot usage
- **AND** snapshots and backups retain their normal policies, the separate `hindsight-chatgpt` claim stays intact and no workload replacement is required

#### Scenario: Processing resumes

- **WHEN** database writes are available and queued work is eligible
- **THEN** PostgreSQL and the API are ready and the existing worker advances the original queue without manual edits, replay or backfill

#### Scenario: Expansion cannot be verified

- **WHEN** binding identity, usable space or recovery is uncertain
- **THEN** operators hold further changes and preserve both claims and recovery points without shrinking, recreating or rebinding storage
