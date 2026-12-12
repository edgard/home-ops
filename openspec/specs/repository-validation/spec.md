# repository-validation Specification

## Purpose

Give contributors repeatable deployment checks and preserve the operator interface through infrastructure refactoring.

## Requirements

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

### Requirement: Required monitoring scenarios

CI SHALL execute all configured MetricsQL scenarios against the matching deployed VictoriaMetrics release and fail on missing, unverified or incompatible tooling.

#### Scenario: Missing runner

- **WHEN** the runner cannot be verified or any required scenario is skipped
- **THEN** the test job and Quality Gate cannot pass

#### Scenario: Offline developer run

- **WHEN** the local test suite runs without the optional binary
- **THEN** the remaining offline tests execute and monitoring skips are reported explicitly

#### Scenario: Required coverage

- **WHEN** CI evaluates the provisioned rules
- **THEN** it checks missing probes and scrapes, controller loss versus intentional pause, missing versus suspended applications and overdue backups through suspension, stale success and recovery
- **AND** missing collection, skipped scenarios or changed pending windows inconsistent with the intended behavior fail the gate

### Requirement: Operator compatibility

Existing public tasks SHALL preserve arguments, aliases, scoped credentials, destructive confirmations and resource destinations.

#### Scenario: Legacy invocation

- **WHEN** an operator uses the platform:create alias or filters argo:sync by app
- **THEN** the original workflow and target selection remain available

#### Scenario: Backendless validation

- **WHEN** the contributor runs the infrastructure lint task
- **THEN** locked providers validate without remote state access or changes to the lockfile

#### Scenario: Destructive workflow

- **WHEN** required target identity or teardown confirmation is absent
- **THEN** the refactored commands cannot remove resources or reset the node

#### Scenario: Infrastructure equivalence

- **WHEN** the same infrastructure inputs are evaluated after simplification
- **THEN** Cloudflare resource identities, Tailscale access destinations, DNS and approved prefixes, backend, default workspace and private plan handling remain unchanged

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
