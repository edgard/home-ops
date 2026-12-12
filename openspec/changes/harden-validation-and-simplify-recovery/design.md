# Design

## Context

At b211bf27, 61 operational Python assertions occur in validation/sources.py (22), data.py (25), helm.py (5), kubernetes.py (5) and alert_inventory.py (4). An in-memory change from values.yaml to missing.yaml in the template failed normally and passed selection with PYTHONOPTIMIZE=1. The inventory writer also uses assertions before replacing the rules file. These are baseline observations to recheck during implementation.

## Goals / Non-Goals

Preserve normal valid results and make rejection independent of interpreter settings. Keep the existing Task interface, Helm and Jsonnet engines, CI jobs, offline recovery and GitOps layout. No general Go template engine, new lint framework, global size limit, dependency migration, production recovery exercise or live cleanup.

## Decisions

### Make each decision explicit

Replace operational assertions with ordinary control flow and explicit exceptions. Reuse safe input errors where appropriate. Preserve short-circuit evaluation, especially around absent fields, and keep diagnostic construction free of payloads. Catch expected failures at command boundaries. Reject invalid inventories before creating output and verify the Applications and scrapes marker pairs individually. Counting two matches alone can miss two copies of one section. Preserve the existing atomic replacement for valid changes.

Clearing environment variables in Task would leave direct Python callers exposed. Refusing optimized Python entirely would also reject valid input. Keep normal assertions in tests. Use fresh interpreters for comparisons and check return codes from an unoptimized harness so the test itself cannot silently lose its checks.

### Reduce selection complexity with a parity check

Compare the existing bounded template handling with separating branch selection from validation of the resulting source mappings. Preserve literal spaces and distinguish a template expression from static text that resembles the normalized expression. Reject unsupported branch scope or overrides. Exercise both CRD paths regardless of current apps. Keep the independent comparison with validation/helm.py and the intended Git target. No extra chart fetch or render. Keep the hardened baseline if the candidate is harder to audit or loses a rejection.

### Keep storage responsibilities clear

The platform filter already has helpers for retained bindings, CSI identity, preparation and empty-site inventory. Start at storage_bindings and its caller in ansible/roles/platform/tasks/inspect_bindings.yml. Evaluate extracting inventory classification and mode-specific decisions inside the plugin. Avoid additional plugin import paths unless demonstrated necessary. Restored verification uses existing mode plus recovery evidence. Preserve Ansible filter names, arguments, error ordering, the bound and missing results, and the independent writer fence. Require parity in both Python and Ansible before adopting a change.

### Measure validation cost during review

Use the same inputs and tool versions for each comparison. Count physical lines in validation/*.py excluding test_*.py and conftest.py. Separate the cost of the correctness fix from any simplification. Record distinct Helm pulls, per-release renders, dependencies and offline boundaries. The prior 1,435 lines, 16 pulls and 46 renders are comparison points. Assess duplicated decisions and readability alongside counts. Put evidence in the PR and durable guidance in validation/README.md. Avoid a line-count gate or permanent measurement scripts.

### Separate ownership from authorization

Use the existing gitops-resource-ownership procedure. Recheck the intended cluster and compare two authenticated Argo observations with Kubernetes metadata after normal reconciliation. Use only partial object metadata for Secrets. Never export credentials, retrieve Secret bodies or publish raw logs. Compare PR #622 aggregates without assuming historical UID continuity. Check the initial admin and bootstrap objects against provisioning policy and the verification Restore against drill retention. For failed pods check owner, replacement readiness and latest job outcome. Trace the cryptography warning with the locked local environment and offline syntax checks. Record an owner, evidence and next step for unresolved items. Report access gaps and keep incomplete verification open. Deletion, rotation, suppression and dependency changes require their own review.

## Risks / Trade-offs

- Exception changes may expose values or mask earlier failures → inject sentinel inputs, verify sanitized diagnostics and inspect the first failing check.
- Shared assumptions may hide drift → keep independent deployment, recovery and credential checks and compare parsed objects by identity.
- A storage refactor can change admission on partial inventories → compare both accepted results and rejection reasons using synthetic inventories.
- Historical resources may still be necessary → preserve them and record uncertainty when metadata cannot establish lifecycle.

## Migration Plan

Deliver one draft PR with separately reviewable correctness, simplification and documentation commits. Keep temporary fixtures outside the checkout. Compare deployment files, rendered objects, inventory and offline recovery batches with the baseline. Revert optional refactors independently if parity fails. Keep the optimization fix in place. If that fix must be reverted, require unoptimized validation and generation until a replacement is verified. No deployment migration is expected.
