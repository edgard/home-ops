# Proposal

## Why

Removing Bazarr's verification ConfigMap in an isolated checkout still let `task generate:check` pass. The repository needs a clear check for missing workload inputs, simpler rules for finding and rendering assets, and evidence about which operational complexity is worth keeping.

## What Changes

- Check required ConfigMap and Secret references and selected keys across the existing Kubernetes render, including each media verifier and effective ExternalSecret outputs.
- Simplify the Jsonnet validation path while preserving import isolation, native rendering fidelity and independent offline recovery checks.
- Give operators a repeatable, read-only way to investigate Argo CD orphan warnings and distinguish expected controller output from ownership gaps.
- Consolidate application and manifest discovery and check what the ApplicationSet actually selects across supported template variations.
- Review Ansible storage, credential and release responsibilities against failure simulations. Record which boundaries to keep or simplify.
- Compare current tool provisioning with a consolidated alternative on macOS and Linux. Record a decision and migration costs before considering adoption.

## Capabilities

### New Capabilities

- `gitops-resource-ownership` covers evidence, classification and safe disposition of Argo CD orphan warnings.

### Modified Capabilities

- `repository-validation` adds selection parity, confined rendering checks and required workload dependency validation.

## Impact

Changes affect validation modules, Task and CI checks, operator guidance and review evidence. Existing application-assets, platform-recovery, credential-delivery and alert-coverage contracts continue to apply. Keep Argo inputs, workload behavior, public commands and recovery access unchanged. This scope excludes live remediation, project ignore changes, a platform rewrite and toolchain migration.
