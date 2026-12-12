# Spec Delta

## ADDED Requirements

### Requirement: Optimization-independent validation

Repository validation and alert inventory generation SHALL enforce the same input and data safeguards under normal Python, -O, -OO and equivalent PYTHONOPTIMIZE settings. The contract SHALL hold for direct validation calls, module entry points and their Task and CI callers. Failures SHALL identify the affected check safely without printing configuration payloads.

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
