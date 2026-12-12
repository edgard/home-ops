# gitops-resource-ownership Specification

## Purpose

Help operators distinguish controller-created resources from GitOps ownership gaps while keeping unexpected resources visible.

## Requirements

### Requirement: Read-only orphan inventory

Operators SHALL be able to reproduce an inventory of Argo CD orphan findings with observation time, revision, project and namespace coverage, affected Applications and distinct resource identities without changing live state or retrieving Secret contents.

#### Scenario: Shared namespace

- **WHEN** several Applications report the same group, kind, namespace, name and UID
- **THEN** the report counts one resource and retains all reporting Applications separately from the resource count

#### Scenario: Partial visibility or replacement

- **WHEN** metadata is unavailable, the UID changes between observations or a namespace cannot be inspected
- **THEN** the report identifies the uncertainty or replacement and does not claim complete coverage or a confirmed stale resource

#### Scenario: Clean observation

- **WHEN** all intended namespaces are covered and there are no warnings
- **THEN** the report records the checked scope and zero findings for that observation without relying on a historical count

### Requirement: Evidence-based disposition

The audit SHALL distinguish expected controller output, missing Git ownership, potentially stale resources and unknown ownership using desired state, tracking and owner evidence. It SHALL preserve warnings and record a follow-up for unresolved findings.

#### Scenario: Controller output

- **WHEN** a controller and its declared parent explain a resource
- **THEN** the report identifies the supporting evidence and records the resource as expected without suppressing its entire kind

#### Scenario: Missing or conflicting ownership

- **WHEN** tracking disagrees with desired state, an old producer disappears or evidence remains ambiguous
- **THEN** the report distinguishes a Git gap, stale candidate or unknown, records the next verification and leaves the resource intact

#### Scenario: Proposed remediation

- **WHEN** adoption, cleanup or an ignore rule is considered
- **THEN** the audit ends with a separate proposal for review and leaves resources and monitoring unchanged
- **AND** an ignore proposal identifies all affected namespaces and demonstrates that unrelated unexpected objects remain visible
