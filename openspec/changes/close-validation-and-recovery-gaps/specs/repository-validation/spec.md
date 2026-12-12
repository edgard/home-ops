# Spec Delta

## MODIFIED Requirements

### Requirement: Effective application selection

Kubernetes lint, task check and required CI validation SHALL accept equivalent ApplicationSet selection and reject unsupported or divergent deployment inputs independently of current file matches. Argo's effective repository, revision, chart, release, values, directory, CRD source and destination SHALL agree with the intended GitOps target and the local render.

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
