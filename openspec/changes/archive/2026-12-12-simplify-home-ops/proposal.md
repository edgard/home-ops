# Proposal

## Why

Recovery can miss writable parent mounts and claims that backup validation accepts. Credential checks can accept stale templates or empty fields, while CI can skip six MetricsQL scenarios when the test runner is absent and substantial application programs are hard to review inside YAML.

## What Changes

- Reconcile backup and recovery inventories, fence storage writers and preserve verified handoff throughout Ansible simplification.
- Check credential delivery from scoped provider reads through populated target keys, including consumers with implicit Secret names and safe token rollback.
- Maintain scripts, dashboards and rules alongside their consumers. Generate committed ConfigMaps and check for drift without changing Argo source selection.
- Consolidate the media verification program while retaining independent workloads and version pins.
- Require a release-matched VictoriaMetrics runner in CI and close gaps in controller, application suspension and overdue backup coverage. Simplify validation, Task and OpenTofu configuration with equivalent outputs.

## Capabilities

### New Capabilities

- `platform-recovery` — protected claim discovery, exclusive recovery and verified GitOps release.
- `credential-delivery` — scoped preflight, fresh application credentials and recoverable rotation.
- `application-assets` — reproducible application payloads and independent media startup.
- `repository-validation` — operator-compatible checks, asset drift detection and required monitoring execution.

### Modified Capabilities

None. The active `durable-alert-coverage` change owns alert semantics. This change covers execution of those checks.

## Impact

One draft PR affects Ansible, application assets, validation, Task, CI, Terraform and related wiki pages. Contributors gain `task generate` and `task generate:check` and need kubectl for generation. Existing Argo consumers still read committed files. No infrastructure migration, new root directory, credential rotation or production restore is required.
