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

#### Scenario: Workstation system disk

- **WHEN** the declared workstations/hermes-root claim requests its exact approved static binding
- **THEN** the platform keeps it out of managed ZFS claim provisioning and CSI backup selection and requires a separate guest recovery path
- **AND** a different namespace, name, class or binding cannot use that exception

## ADDED Requirements

### Requirement: Workstation disk admission

The platform SHALL release the workstation disk only for a verified physical target, bounded allocation and exclusive storage operation with an explicit creation or recovery intent. Automatic reconciliation SHALL never seed or overwrite a system disk.

#### Scenario: First installation

- **WHEN** admission proves an empty dedicated directory, a verified Debian image, sufficient space, an exclusive lock and no competing writers
- **THEN** a single complete disk is published on the SSD before its retained volume is made available to the exact claim UID
- **AND** system partitions, pool discovery and unrelated volumes are unchanged

#### Scenario: Unavailable reserve

- **WHEN** the full disk commitment and maximum concurrent temporary storage would leave less than 30% of the host filesystem free
- **THEN** allocation or expansion is refused before writing and the operator can identify the capacity shortfall

#### Scenario: Interrupted or conflicting preparation

- **WHEN** a partial disk, unknown prior installation, conflicting writer, unexpected mount, stale claim identity, lock loss or failed verification is detected
- **THEN** the operation stops without publishing or replacing storage and preserves existing evidence for inspection

#### Scenario: Cold platform recovery

- **WHEN** platform recovery encounters an absent workstation disk or the approved unbound claim awaiting separate admission
- **THEN** the rest of the verified platform can recover without creating a replacement disk or booting an unverified guest
- **AND** an unexpected binding fails verification and all existing mandatory storage checks remain in force

#### Scenario: Retained disk

- **WHEN** an operator requests reattachment after a rebuild
- **THEN** the physical source, path, installation identity, current claim ownership and offline disk checks must pass before use and a stale binding is never silently adopted

### Requirement: Workstation retirement

Teardown SHALL protect retained workstation data independently of OpenEBS resources and preserve existing target and confirmation checks.

#### Scenario: Routine rollback

- **WHEN** a functioning workstation is retired from service
- **THEN** the final export is captured and verified while the guest is reachable, the guest is stopped and subsequent reconciliation preserves the retained disk and backups

#### Scenario: Destructive teardown

- **WHEN** platform removal or system-disk reset is requested with an active guest, an unretired disk, a retained binding or an unverifiable storage inventory
- **THEN** the destructive operation stops even when no OpenEBS volumes remain
