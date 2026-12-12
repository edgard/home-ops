# Spec Delta

## MODIFIED Requirements

### Requirement: Reproducible assets

Standalone file-backed ConfigMaps SHALL render deterministically from the committed manifest and native text files alone, without a cluster, credentials, network access, tracked output copies or edits to unrelated files.

#### Scenario: Repeat generation

- **WHEN** a contributor renders the same committed inputs twice and runs task generate twice
- **THEN** both renders agree, the second generation changes nothing and deployment preserves data keys, exact text including final newlines, metadata and mounted permissions

#### Scenario: Invalid ownership

- **WHEN** an input is missing, a key or output collides or an unrelated file would be overwritten
- **THEN** validation fails before publishing a partial set or modifying unrelated files

#### Scenario: Committed export

- **WHEN** Argo or an offline operator renders only committed deployment inputs
- **THEN** the same ConfigMap names, namespaces, annotations and data resolve without running a repository generation step

## ADDED Requirements

### Requirement: Single source for standalone payloads

Each standalone file-backed ConfigMap SHALL have one application-owned manifest and import each payload as literal text from its owning application or a shared script in its category. Chart-owned configuration SHALL remain under the existing chart.

#### Scenario: Format migration

- **WHEN** the current 22 standalone ConfigMaps across 16 applications change representation
- **THEN** all 22 objects match the prior parsed objects, including embedded template syntax, explicitly named keys and trailing whitespace
- **AND** all other resources, labels, pod templates, reload behavior, storage and bootstrap order are unchanged

#### Scenario: Shared media verification

- **WHEN** only the category-level media verification script changes
- **THEN** Bazarr, Jellyfin, qBittorrent, Radarr, Sonarr and Unpackerr each receive their own updated ConfigMap at wave -1
- **AND** no seventh application, shared runtime ConfigMap or dependency on another consumer is introduced

### Requirement: Continuous GitOps ownership

The automated ApplicationSet SHALL preserve one producer for each resource throughout migration and rollback, including when child Applications reconcile at different times.

#### Scenario: Child still selects YAML only

- **WHEN** any managed child still has the old selector, its ownership is unclear or its rendering capability is unverified
- **THEN** the conversion release remains blocked and its existing YAML stays available

#### Scenario: Expanded selector

- **WHEN** the expanded selector reads either the previous YAML tree or the converted tree
- **THEN** every intended manifest is selected exactly once and chart metadata, values and native payload files are excluded

#### Scenario: Rollback during partial convergence

- **WHEN** the format conversion is reverted
- **THEN** restore all previous YAML producers and their matching source files together while both formats remain accepted
- **AND** verify every child's restored resources and health before any selector narrowing

### Requirement: Independent cold recovery

Operators SHALL be able to prepare the required ConfigMaps from a verified checkout before Argo or workloads are running, without enabling writers or expanding the recovery operation.

#### Scenario: Selective recovery

- **WHEN** the Velero or backup gateway recovery stage needs configuration
- **THEN** the operator can render only velero-node-agent and velero-appdata-policy for Velero or only backup-store-scripts for the gateway
- **AND** existing storage, credential, lock, identity and sequencing requirements remain in force without starting routes, schedules, maintenance or workloads through this step

#### Scenario: Incomplete recovery inputs

- **WHEN** the renderer is missing or incompatible, an import fails or the expected set of identities or keys differs
- **THEN** the operator stops before applying any object in the affected batch or consuming stale output
