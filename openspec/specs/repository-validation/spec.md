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

Full validation SHALL verify each of the six media applications independently retains its own wave -1 verification ConfigMap, shared script import, read-only verifier mount, invocation and reload trigger. The verifier itself SHALL receive the correct read-only boot directory and media claim at the paths used by its script.

#### Scenario: Bazarr producer deletion

- **WHEN** only bazarr-verify-media.configmap.jsonnet is removed
- **THEN** Kubernetes lint and the full gate identify the missing Bazarr input even if the remaining assets render successfully

#### Scenario: Paired deletion or miswiring

- **WHEN** a consumer loses both the verifier and producer or uses another consumer's map, the wrong key, wave, mount or reload target
- **THEN** validation rejects that consumer even when every remaining reference resolves

#### Scenario: Boot marker unavailable to verifier

- **WHEN** any verifier lacks the read-only mount of host directory /run/home-ops-storage at /storage-check, including Bazarr mounting it at /wrong-storage-check
- **THEN** full validation identifies the application and failed mount even if the main container has the correct mount

#### Scenario: Incorrect media binding

- **WHEN** the verifier's /media mount is missing, writable, ambiguous, redirected by subPath or subPathExpr, or backed by anything other than the media claim in the media namespace
- **THEN** full validation rejects the binding before delivery

#### Scenario: Independent verifier and application permissions

- **WHEN** Bazarr, Jellyfin, qBittorrent, Radarr, Sonarr and Unpackerr each have the required verifier mounts and valid automatic or explicit reload wiring
- **THEN** validation accepts the existing application-specific main-container access and does not require identical local volume names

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

### Requirement: Proportionate permanent validation

Changes that extend permanent validation SHALL document the concrete failure, why existing checks are insufficient and the added execution and maintenance cost. Standard validation SHALL preserve the serial render, offline checks and existing CI entry points.

#### Scenario: Overlapping checks

- **WHEN** a proposed check duplicates a native validator or existing check with the same scope and failure behavior
- **THEN** the review identifies the existing owner and avoids adding the duplicate
- **AND** an independent recovery or credential safeguard remains in place when it protects a different execution path

#### Scenario: Justified expansion

- **WHEN** a change introduces a permanent safeguard for a failure that existing checks miss
- **THEN** reviewers receive a reproducible failure case and a before-and-after comparison of non-test validation size, chart pulls and render count
- **AND** validating the same application inventory adds no second render, cluster access, operator credentials or network dependency for offline checks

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
