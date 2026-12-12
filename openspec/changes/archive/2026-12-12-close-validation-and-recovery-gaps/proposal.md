# Proposal

## Why

At 343d1cde, Kubernetes lint accepted a nonexistent ApplicationSet values file and a misplaced Bazarr boot-marker mount in a disposable export. The same review found an opaque missing-claim failure, duplicate local Ansible plugins and orphan counts that still need direct Argo evidence.

## What Changes

- Close both validation gaps. Compare Argo's effective inputs with the local render and verify the boot and media mounts used by all six media verifiers.
- Identify missing required persistent volume claims by namespace and name while preserving the distinction between claim preparation and handoff.
- Rebuild the affected local virtual environment reversibly and verify the operator tooling and offline recovery inputs.
- Reconcile the previous metadata-based orphan inventory with authenticated, read-only Argo resource trees. Report uncertainty and leave remediation for separate review.
- Review custom validation for redundant work. Simplify only where before-and-after evidence demonstrates equivalent coverage.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-validation` extends effective application selection and independent media verifier coverage.
- `platform-recovery` adds actionable diagnostics for missing required claims.

## Impact

The expected tracked changes are in validation, the platform storage filter, focused tests and affected wiki pages. The local rebuild and audit are operational tasks with sanitized review evidence. The existing `gitops-resource-ownership` requirements govern the audit. Keep Task, Ansible, Jsonnet, application layout and deployment inputs unchanged. This change excludes credential issuance, live recovery, resource deletion, warning suppression and toolchain migration.
