# repository-validation Specification

## Purpose

Give contributors repeatable deployment checks and preserve the operator interface through infrastructure refactoring.

## Requirements

### Requirement: Read-only drift detection

Both task generate:check and task check SHALL reject stale generated content without writing tracked files.

#### Scenario: Source edit

- **WHEN** a script changes without its committed payload
- **THEN** the check identifies the stale output and exits unsuccessfully without repairing it

#### Scenario: Dependency bump

- **WHEN** Renovate changes a locally managed image pin
- **THEN** generation preserves the edit and unrelated asset checks remain clean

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
