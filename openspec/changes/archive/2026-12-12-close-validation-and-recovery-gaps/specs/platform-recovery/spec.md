# Spec Delta

## ADDED Requirements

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
