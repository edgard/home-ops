# application-assets Specification

## Purpose

Make programs and dashboards maintainable beside their applications while keeping the committed GitOps deployment inputs sufficient.

## Requirements

### Requirement: Reproducible assets

Generation SHALL produce deterministic, application-owned ConfigMaps without cluster access, external credentials or edits to unrelated files.

#### Scenario: Repeat generation

- **WHEN** a contributor runs task generate twice with identical inputs
- **THEN** the second pass changes nothing and respects data keys, final newlines, metadata and mounted permissions

#### Scenario: Invalid ownership

- **WHEN** a source is missing, a key or output collides or an unrelated file would be overwritten
- **THEN** generation fails before publishing any partial set

#### Scenario: Committed export

- **WHEN** Argo or recovery consumes only committed deployment inputs
- **THEN** existing paths and resource names resolve without running generation

### Requirement: Backup payload compatibility

Extracted backup programs SHALL preserve existing coverage, retention, enrollment and mirror safeguards.

#### Scenario: Missing evidence

- **WHEN** a due slot, required workstation snapshot or required upload is missing despite later successes
- **THEN** coverage still reports the gap under existing deadlines and exclusions

#### Scenario: Interrupted replication

- **WHEN** enrollment differs or transfer or receipt verification fails
- **THEN** identity mismatch blocks outbound replication and an unverified pending snapshot is retained

#### Scenario: Workstation exclusions

- **WHEN** a Windows Documents source omitted from the private required roster is stale but all required roster entries have complete recent snapshots
- **THEN** freshness passes without changing snapshot creation, expiration policy or retained history for that source

#### Scenario: Unsafe maintenance or replication

- **WHEN** the maintenance owner changes or the planned mirror deletion count exceeds 1000
- **THEN** the affected operation stops before changing policy or expiring snapshots, or before destructive synchronization, respectively

#### Scenario: Verified mirror

- **WHEN** the approved identity, frozen snapshot, object checks and published receipt agree
- **THEN** only the matching verified pending snapshot is eligible for release

### Requirement: Monitoring payload compatibility

Provisioned dashboards, rules, notification routes and Linear episode identity SHALL remain stable across extraction.

#### Scenario: Dashboard provisioning

- **WHEN** the same dashboard is regenerated
- **THEN** UID, panel IDs, layout, queries, variables, links and datasource references are preserved

#### Scenario: Repeated notification

- **WHEN** the same episode is delivered twice and later recovers
- **THEN** delivery uses one deterministic issue ID and updates that issue without leaking private annotations

#### Scenario: Administrative resolution

- **WHEN** an administrative resolution arrives or delivery is retried after partial success
- **THEN** the relay skips administrative closure and retries real episodes without duplicating issues or overwriting operator notes

### Requirement: Independent media startup

Each of the six media consumers SHALL verify the current boot and intended ZFS mount before starting independently of other media applications.

#### Scenario: Mismatch

- **WHEN** the boot marker is stale or /media resolves to an unexpected mount
- **THEN** the application cannot start

#### Scenario: Shared script changes

- **WHEN** the script is updated and one media application is absent
- **THEN** each remaining consumer receives its own updated program and reruns verification on restart without depending on the absent app

#### Scenario: Initial migration

- **WHEN** existing Application sources reconcile the new tree
- **THEN** each consumer receives its own script before its workload starts, mounts it read-only in the verifier and retains independent image pins, workload permissions and media access
