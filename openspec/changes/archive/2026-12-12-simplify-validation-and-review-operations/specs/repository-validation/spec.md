# Spec Delta

## ADDED Requirements

### Requirement: Required workload inputs

Local Kubernetes lint, task check and required CI validation SHALL resolve required ConfigMap and Secret references in rendered Pods and standard workload templates by kind, effective namespace, name and selected keys across the full rendered inventory without live credentials. Diagnostics SHALL identify the consumer, field and missing dependency without disclosing values.

#### Scenario: Missing producer

- **WHEN** a Pod, controller template or CronJob references a missing required object through envFrom, a volume or a projected source, including init container use
- **THEN** validation fails even if the same name exists in another namespace or under another kind

#### Scenario: Selected keys and paths

- **WHEN** an env key, volume item key or static mounted file subPath is absent after applying item path mappings
- **THEN** validation fails for the required input even if its producer exists

#### Scenario: Valid and optional inputs

- **WHEN** a required input is supplied by a later chart or directory resource and a separate explicitly optional reference is absent
- **THEN** validation accepts the resolved input and optional absence regardless of render order

#### Scenario: Secret delivery semantics

- **WHEN** a tracked ExternalSecret uses a default or explicit target with no template or a default or explicit Replace template
- **THEN** only mapped keys without a template or template data keys with Replace satisfy consumers at that target and conflicting producers fail validation

#### Scenario: Unsupported delivery intent

- **WHEN** a tracked ExternalSecret uses template mergePolicy Merge, templateFrom, dataFrom or ambiguous mappings
- **THEN** validation rejects it consistently with Ansible handoff even if a requested key appears in the input

#### Scenario: Image pull credentials

- **WHEN** a rendered Pod or standard workload template explicitly lists imagePullSecrets
- **THEN** each name requires a Secret in the workload namespace or a matching external ownership contract without checking credential values
- **AND** reported coverage excludes service-account injection and operator-specific custom resource fields

#### Scenario: Dynamic selection

- **WHEN** a required key or file selection in an otherwise supported reference depends on runtime expansion
- **THEN** validation fails unless a scoped contract identifies the consumer field, owner, object and permitted selections

#### Scenario: External ownership

- **WHEN** a required input cannot be inferred statically
- **THEN** validation requires an exact documented owner and matching object and key contract, rejects stale exceptions and leaves unrelated missing inputs detectable

### Requirement: Independent media verifier coverage

Full validation SHALL verify each of the six media applications independently retains its own wave -1 verification ConfigMap, shared script import, read-only verifier mount, invocation and reload trigger.

#### Scenario: Bazarr producer deletion

- **WHEN** only bazarr-verify-media.configmap.jsonnet is removed
- **THEN** Kubernetes lint and the full gate identify the missing Bazarr input even if the remaining assets render successfully

#### Scenario: Paired deletion or miswiring

- **WHEN** a consumer loses both the verifier and producer or uses another consumer's map, the wrong key, wave, mount or reload target
- **THEN** validation rejects that consumer even when every remaining reference resolves

### Requirement: Effective application selection

Validation SHALL accept equivalent ApplicationSet directory selectors and reject unsupported or divergent selection independently of current file matches.

#### Scenario: Equivalent forms

- **WHEN** quoting, whitespace or include alternative order changes without changing selection
- **THEN** discovery yields the same applications and files with and without a separate CRD source

#### Scenario: Drift hidden by present files

- **WHEN** a generator or directory path changes scope, recursion is disabled, a supported suffix disappears, an exclusion hides files or another source duplicates deployment
- **THEN** validation fails even if the current checkout lacks an example of the affected file type

#### Scenario: Unexpected matches

- **WHEN** a nested file, symlink, stray Jsonnet manifest or expanded selector could introduce undeclared deployment inputs
- **THEN** validation rejects the change and keeps application metadata, values and native payloads outside the deployment manifest inventory

### Requirement: Confined asset checks

Asset checks SHALL enforce the supported literal text import boundary before evaluating manifests and preserve native rendering fidelity under a verified compatible renderer.

#### Scenario: Restricted evaluation

- **WHEN** a manifest uses executable expressions, computed imports, binary imports or an unauthorized file disguised by path traversal
- **THEN** the check fails before reading unauthorized inputs and reports no file contents

#### Scenario: Offline scope

- **WHEN** task generate:check runs on valid assets and current alert inventory with installed prerequisites and no network
- **THEN** it succeeds without rendering charts, contacting the cluster or modifying tracked files and its documented scope distinguishes full dependency validation

#### Scenario: Interrupted recovery publication

- **WHEN** staging fails or the process is interrupted immediately before or after the atomic directory publication
- **THEN** a previously absent destination is either absent or contains the complete verified private batch, never a partial set

#### Scenario: Destination conflict

- **WHEN** the destination already exists or appears between staging and publication
- **THEN** publication fails without replacing or modifying the existing destination, even if it is empty
