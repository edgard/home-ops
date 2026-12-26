# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
