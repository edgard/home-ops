# Spec Delta

## MODIFIED Requirements

### Requirement: Effective application selection

Kubernetes lint, task check and required CI SHALL accept equivalent selection and reject unsupported or divergent inputs regardless of current file matches. Before chart retrieval, validation SHALL check all root sources, template syntax and per-app difference rules. Argo’s effective repository, revision, chart, release, values, directory, CRD source and destination SHALL agree with the intended GitOps target and local render.

#### Scenario: Equivalent forms

- **WHEN** quoting, whitespace or include alternative order changes without changing selection
- **THEN** discovery yields the same applications and files with and without a separate CRD source

#### Scenario: Drift hidden by present files

- **WHEN** a generator or directory path changes scope, recursion is disabled, a supported suffix disappears, an exclusion hides files or another source duplicates deployment
- **THEN** validation fails even if the current checkout lacks an example of the affected file type

#### Scenario: Unexpected matches

- **WHEN** a nested file, symlink, stray Jsonnet manifest or expanded selector could introduce undeclared deployment inputs
- **THEN** validation rejects the change and keeps application metadata, values and native payloads outside the deployment manifest inventory

#### Scenario: Missing or substituted values file

- **WHEN** the chart references a nonexistent file, a different application's values, a broken values alias or an additional override absent from the local render
- **THEN** validation fails and identifies the mismatched source or field without printing values, even if the local chart renders successfully

#### Scenario: Coordinated revision or destination drift

- **WHEN** the generator and its values both switch away from the intended repository or master revision, or the effective destination cluster, category namespace or release changes
- **THEN** validation rejects the mismatch even when all referenced files exist

#### Scenario: Chart and CRD parity

- **WHEN** chart identity, chart version, optional CRD repository, revision, path, selector or chart CRD handling diverges from the application metadata and local render
- **THEN** validation rejects the affected source and accepts matching applications with or without a separate CRD source

#### Scenario: Complete root deployment

- **WHEN** the root selects exactly one source each for `argocd/namespaces`, `argocd/projects` and `argocd/appsets` from `https://github.com/edgard/home-ops.git` at `master`
- **THEN** validation accepts equivalent ordering of those distinct sources and preserves the existing root destination check
- **AND** removing, duplicating, substituting, filtering or adding a source or changing any repository or revision fails even when local files are unchanged

#### Scenario: Per-application reconciliation rules

- **WHEN** application metadata supplies a nonempty `ignoreDifferences` list
- **THEN** validation requires the child Application to receive that exact list once, including all configured Secret field pointers
- **AND** an absent or empty list produces no field, both with and without a separate CRD source

#### Scenario: Missing or altered propagation

- **WHEN** the conditional forwarding block is removed, duplicated, made unconditional, moved under the CRD condition or changed to substitute or drop entries
- **THEN** validation fails with a diagnostic identifying the affected template field or condition

#### Scenario: Invalid expression disguised by normalization

- **WHEN** a supported expression contains an unmatched quote, broken delimiter or unconsumed token, or a literal replaces a required expression
- **THEN** validation rejects the template before chart retrieval without echoing its contents
- **AND** equivalent supported formatting remains valid without changing quoted string contents

### Requirement: Optimization-independent validation

Repository validation and alert inventory generation SHALL enforce identical input and data safeguards under normal Python, -O, -OO and equivalent PYTHONOPTIMIZE settings across direct calls, modules, Task and CI. Inventory names SHALL use lowercase ASCII letters, digits and internal hyphens only, with alphanumeric endpoints. Failures SHALL identify the affected check without disclosing configuration payloads.

#### Scenario: Divergent ApplicationSet values

- **WHEN** the chart selects a missing or cross-application values file under any supported optimization setting
- **THEN** selection validation rejects the mismatch before chart retrieval even when the local values file exists
- **AND** Kubernetes lint and the full gate fail with a diagnostic identifying the values source

#### Scenario: Invalid chart or rendered data

- **WHEN** a chart source is invalid, an application renders no resources, a populated Secret is found, a PVC rollout is unsafe or backup coverage is incomplete
- **THEN** each applicable check independently rejects its invalid input with optimization enabled or disabled
- **AND** command-line validation exits unsuccessfully without disclosing Secret data, rendered payloads or parser excerpts

#### Scenario: Invalid alert inventory input

- **WHEN** application names are invalid or duplicated, scrape identities collide or a required inventory section is missing
- **THEN** both inventory generation and check mode fail before replacing the rules file and preserve its original bytes

#### Scenario: Valid and stale inputs

- **WHEN** equivalent valid inputs are processed under different optimization settings
- **THEN** discovery, selection, resource identities, payloads and generated alert inventory agree across settings
- **AND** valid but stale inventory fails read-only checks without writes and explicit generation corrects only the derived sections

#### Scenario: Invalid root or child name

- **WHEN** the root metadata name or any child directory name is empty, non-string where applicable, starts or ends with a hyphen, or contains uppercase letters, underscores, dots or whitespace
- **THEN** both inventory generation and check mode fail with a safe Application name diagnostic before replacing any bytes
- **AND** validation never trims or rewrites an invalid name to make it eligible

#### Scenario: Valid inventory boundaries

- **WHEN** unique names include a single lowercase letter, a single digit or internal hyphens
- **THEN** inventory generation preserves their exact identities and repeated generation yields identical bytes
- **AND** a duplicate across the root and children still fails both modes without writes
