# Spec Delta

## MODIFIED Requirements

### Requirement: Read-only drift detection

Both task generate:check and task check SHALL reject stale derived alert inventory and invalid file-backed ConfigMaps without writing tracked files. Task generate SHALL refresh the derived inventory while leaving unrelated sources and deployment inputs intact.

#### Scenario: Source edit

- **WHEN** a contributor edits only an imported script
- **THEN** the next render contains the new text and neither check requires or writes a committed payload copy

#### Scenario: Dependency bump

- **WHEN** Renovate changes a locally managed image pin
- **THEN** generation preserves the edit and unrelated asset checks remain clean

#### Scenario: Monitoring drift

- **WHEN** application discovery or scrape targets change without the corresponding expected inventory
- **THEN** both read-only checks fail and identify the stale inventory
- **AND** the existing alert inventory command and task generate produce the same corrected rules without changing notification templates, query timing or unrelated rules

## ADDED Requirements

### Requirement: Consistent application discovery

Application discovery SHALL preserve the existing application inventory, reserve the category-level scripts directory for shared files and reject malformed application directories.

#### Scenario: Reserved directory

- **WHEN** the media script moves to apps/media/scripts/verify-media.sh
- **THEN** Argo, validation, the wiki and alert inventory still discover the same 46 children and the root remains separately monitored

#### Scenario: Invalid application

- **WHEN** a category scripts directory contains application metadata or deployable manifests, or another application directory lacks app.yaml or values.yaml
- **THEN** validation fails rather than silently dropping or enrolling the directory

### Requirement: Effective manifest validation

CI and local repository validation SHALL check the complete set selected for deployment, including all file-backed ConfigMaps, with equivalent rendering behavior and sanitized failures.

#### Scenario: Mixed inputs

- **WHEN** the repository contains YAML, YML and file-backed ConfigMap manifests
- **THEN** validation includes each selected resource exactly once in applicable Kubernetes schema, deprecation and data checks, including Velero policy coverage
- **AND** claims and ExternalSecrets remain visible to the existing recovery and credential inventories

#### Scenario: Unsupported producer

- **WHEN** a new manifest emits an array, a resource other than one namespaced ConfigMap, a duplicate identity, an unexpected namespace or a manifest missed by the selector
- **THEN** the gate fails before delivery and identifies the offending source without printing payloads

#### Scenario: Unsafe or unavailable import

- **WHEN** a manifest requests a missing file, symlink escape, undeclared sibling application, different category, absolute path, untracked file or non-text payload
- **THEN** the gate rejects it without disclosing file contents or fetching remote data

#### Scenario: Tooling failure

- **WHEN** the required renderer is absent, unverified in CI, incompatible with deployed rendering, times out or returns invalid data
- **THEN** the affected local check or CI job fails and the Quality Gate cannot pass on a skipped rendering job
