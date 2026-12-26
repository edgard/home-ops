# Spec Delta

## MODIFIED Requirements

### Requirement: Consistent application discovery

Application discovery SHALL preserve existing children when applications are added, reserve the category-level scripts directory for shared files and reject malformed application directories. Argo, validation, the wiki and alert inventory SHALL agree on the complete set of children at the selected revision.

#### Scenario: Reserved directory

- **GIVEN** a baseline containing 46 children
- **WHEN** the media script moves to apps/media/scripts/verify-media.sh
- **THEN** Argo, validation, the wiki and alert inventory still discover the same 46 children and the root remains separately monitored

#### Scenario: Invalid application

- **WHEN** a category scripts directory contains application metadata or deployable manifests, or another application directory lacks app.yaml or values.yaml
- **THEN** validation fails rather than silently dropping or enrolling the directory

#### Scenario: Virtualization and workstation enrollment

- **WHEN** the KubeVirt and Hermes application descriptors join the existing inventory
- **THEN** all discovery paths include each new child exactly once alongside all previous children and keep the root separate
- **AND** missing or duplicate coverage fails validation without weakening existing source selection

## ADDED Requirements

### Requirement: Virtual machine schema compatibility

Deployment validation SHALL check the guest definition against the selected virtualization release even before a controller installs the VM API in the cluster.

#### Scenario: Unavailable or incompatible schema

- **WHEN** the matching guest schema is missing, conflicts with another definition or rejects the proposed VM
- **THEN** the local and CI Kubernetes gates fail with a diagnostic identifying the affected resource or schema without disclosing guest data

#### Scenario: Operator owns runtime definitions

- **WHEN** validation uses a release schema for a controller-installed resource
- **THEN** that input is excluded from deployed sources and validation checks the same guest definition that GitOps delivers

#### Scenario: Incomplete virtualization update

- **WHEN** an operator image, release manifest, operator version setting or guest schema drifts from its pinned release or the proposed Kubernetes target exceeds declared compatibility
- **THEN** validation rejects the combination before deployment and identifies the incompatible inputs
- **AND** a complete supported release passes with the existing application inventory and review policy intact
