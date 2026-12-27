# platform-recovery Specification

## Purpose

Protect application data from competing writers and incomplete recovery before releasing workloads to GitOps.

## Requirements

### Requirement: Exclusive storage access

Preparation and first handoff SHALL reject active GitOps owners and potential writers to protected storage, including overlapping writable host mounts.

#### Scenario: Parent exposes the pool

- **WHEN** a regular, init or ephemeral container can write through /, /var, /var/mnt or a pool descendant
- **THEN** the operation stops before creation or release, including for unresolved overlapping subpaths

#### Scenario: Unrelated mounts

- **WHEN** only read-only mounts, a sibling like /var/mnt/dpool-other or a literal subpath outside the pool are present
- **THEN** the host path check allows progress

#### Scenario: Workload inventory

- **WHEN** an active controller references protected claims or a required inventory API is missing
- **THEN** verification fails even with no running Pods

### Requirement: Claim coverage

Every managed PVC SHALL have an unambiguous recovery path and coverage by both Velero schedules. Only verified, separately owned static bindings SHALL be exempt from managed appdata provisioning and backup selection.

#### Scenario: Raw claim added

- **WHEN** an application adds a supported raw zfs-appdata PVC
- **THEN** it appears exactly once in recovery and both schedule checks

#### Scenario: Hidden or ambiguous storage

- **WHEN** a full render exposes an omitted claim, duplicate identity or unsupported claim template
- **THEN** validation fails with the affected resource identity

#### Scenario: Static volumes

- **WHEN** media/media and backup-system/backup-store match approved static bindings
- **THEN** their separate ownership is preserved without provisioning appdata replacements

#### Scenario: Workstation disks

- **WHEN** workstations/hermes-root and workstations/hermes-projects request their respective approved static bindings
- **THEN** the platform excludes both from managed ZFS claim provisioning and CSI backup selection, with separate guest recovery for selected SSD state only
- **AND** a different namespace, name, class or binding cannot use either exception

### Requirement: Safe preparation and restore

The platform SHALL require verified physical identity, exclusive locking and evidence appropriate to the selected storage mode.

#### Scenario: Partial preparation

- **WHEN** the operator explicitly selects an empty site and matching pending claims belong to this installation
- **THEN** only missing claims are created after admission, with no adoption of foreign data

#### Scenario: Invalid evidence

- **WHEN** a required claim, pool, binding, dataset, held snapshot or zero-write check fails
- **THEN** first release is refused

#### Scenario: Lock conflict

- **WHEN** another holder owns the lock or replaces it during cleanup
- **THEN** a contender cannot enter and cleanup cannot release a replacement lock

#### Scenario: Explicit empty site

- **WHEN** the verified target is empty, the operator selects fresh preparation and all desired storage inputs are supported
- **THEN** only declared application claims are admitted and their bindings must pass inspection before release

#### Scenario: Ambiguous or unsafe first release

- **WHEN** recovery evidence and empty-site selection conflict, both are absent, hardware differs or a fresh site contains foreign retained data
- **THEN** first release is blocked without adopting or deleting storage

#### Scenario: Restored volume with a retained handle

- **WHEN** the actual CSI handle differs from the new PVC UID but matches explicit verified evidence, binding, dataset and untouched held checkpoint
- **THEN** the restored binding is eligible without recreating the volume

#### Scenario: Chart fetch failure

- **WHEN** a required chart cannot be fetched
- **THEN** preparation identifies the affected chart without creating claims or releasing workloads

### Requirement: Verified GitOps handoff

Handoff SHALL require explicit authorization, verified root revisions, stable ownership of expected children and fresh application secret delivery within bounded checks.

#### Scenario: Before first release

- **WHEN** a writer appears or remote master diverges during storage inspection
- **THEN** root application is withheld

#### Scenario: Reconciliation race

- **WHEN** root revisions, ApplicationSet UID or expected child ownership change on final reread
- **THEN** handoff reports failure and identifies the failed stage without claiming rollback of released workloads

#### Scenario: Independent deadlines

- **WHEN** GitOps verification exceeds its configured limit of at most 300 seconds or credential verification exceeds its separate limit of at most 600 seconds
- **THEN** the operation reports the failed stage, rejects late success and releases only its own lock

#### Scenario: Existing installation

- **WHEN** an existing live root belongs to the expected project, destination and repository sources
- **THEN** handoff verifies existing bindings without treating the installation as empty or requiring first-release evidence

### Requirement: Talos lifecycle compatibility

Talos operations SHALL preserve verified physical targets and the guarded ZFS discovery sequence.

#### Scenario: Routine reapply

- **WHEN** the generated machine, hardware and upgrade targets agree and no conflicting staged configuration exists
- **THEN** applying configuration preserves the active pool discovery policy

#### Scenario: Inconsistent storage release

- **WHEN** pool identity, four member identities or required release confirmation cannot be verified
- **THEN** the release cannot broaden disk discovery

### Requirement: Missing claim diagnostics

Given a complete inventory, storage verification SHALL identify each absent required PVC by namespace and name before inspecting its binding. Missing claims SHALL block release without exposing inventory payloads, creating replacement storage or changing the selected recovery mode.

#### Scenario: Existing installation

- **WHEN** an existing installation lacks a desired appdata claim or the required media/media claim
- **THEN** handoff stops with the missing identities and a clear claim error instead of a metadata lookup exception

#### Scenario: First release

- **WHEN** empty-site handoff or restored-site verification lacks one or more required claims
- **THEN** release is refused and the missing identities are listed deterministically even when unrelated extra claims are present

#### Scenario: Preparation preserves eligible omissions

- **WHEN** explicitly authorized fresh preparation sees absent declared appdata claims and all other admission checks pass
- **THEN** only those eligible claims are returned for creation and the operation still refuses a missing mandatory static claim

#### Scenario: Conditional static ownership

- **WHEN** the separately managed backup-system/backup-store claim is absent in a supported mode or already present
- **THEN** absence alone does not require provisioning it and an existing claim must still pass its retained static binding checks

#### Scenario: Unavailable inventory or invalid binding

- **WHEN** the inventory API is unavailable or a present claim has an invalid retained binding
- **THEN** verification stops with the applicable inventory or binding error and does not misclassify that failure as a missing claim

### Requirement: Workstation disk admission

The platform SHALL require verified physical targets, bounded space, exclusive access and explicit creation or recovery intent for workstation disk admission. Automatic reconciliation SHALL never seed or overwrite either disk.

#### Scenario: First installation

- **WHEN** admission proves empty dedicated locations, a verified Debian image, sufficient space, an exclusive lock and no competing writers
- **THEN** each complete disk is published on its approved storage before releasing its retained volume to the exact claim UID
- **AND** system partitions, pool discovery and unrelated volumes are unchanged

#### Scenario: Unavailable reserve

- **WHEN** outstanding disk commitments and peak temporary storage would leave less than 30% of the SSD filesystem free or exceed available pool space
- **THEN** the unsafe operation is refused before writing and the operator can identify the shortfall

#### Scenario: Interrupted or conflicting preparation

- **WHEN** preparation loses its lock, encounters a competing writer, detects an unexpected binding or cannot confirm the outcome of an operation
- **THEN** the VM remains stopped and existing files and bindings are preserved for inspection before retry

#### Scenario: Restart with a bound claim

- **WHEN** either previously bound disk is missing, on the wrong mount, truncated or has an unexpected identity
- **THEN** manual and automatic launches stop before creating, replacing or using an unverified image

#### Scenario: Cold platform recovery

- **WHEN** cold recovery precedes installation of the virtualization APIs or finds absent or pending workstation claims
- **AND** neither workstation volume is bound or available for automatic binding
- **THEN** the rest of the platform can recover without creating a replacement disk or booting an unverified guest
- **AND** discovery errors, unexpected bindings and missing required APIs still fail verification

#### Scenario: Existing volumes during cold recovery

- **WHEN** either workstation volume is already bound or could bind as soon as GitOps creates its claim
- **THEN** first GitOps release requires a verified persistent stop and rejects any volume that could bind without the approved claim UID
- **AND** the guest stays stopped until explicit admission verifies both disks and their current claim identities
- **AND** routine reconciliation of an already commissioned workstation does not require readmission

#### Scenario: Retained system disk

- **WHEN** the operator reattaches a retained system disk after a rebuild
- **THEN** the physical sources, paths, disk identities, claim ownership and offline checks must pass before use
- **AND** previously enabled services cannot contact external systems or execute scheduled work before deliberate release

### Requirement: Workstation retirement

Teardown SHALL protect both retained workstation disks independently of OpenEBS resources and preserve existing target and confirmation checks.

#### Scenario: Routine rollback

- **WHEN** a functioning workstation is retired from service
- **THEN** the final SSD export is verified while the guest is reachable, the guest is stopped and subsequent reconciliation preserves both disks and existing backups without affecting unrelated coverage

#### Scenario: Destructive teardown

- **WHEN** platform removal or system-disk reset is requested with an active guest, an unretired disk, a retained binding or an unverifiable storage inventory
- **THEN** the destructive operation stops even when no OpenEBS volumes remain
