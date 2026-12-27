# forgejo-actions Specification

## Purpose

Run trusted personal Linux workflows in Kubernetes with a familiar GitHub Actions workflow layout, including Docker builds and container tests.

## Requirements

### Requirement: Workflow discovery

Forgejo SHALL run enabled personal workflows on matching push and pull request events with the least practical change to their existing GitHub Actions files.

#### Scenario: Existing workflow directory

- **GIVEN** a trusted repository with Actions enabled and only `.github/workflows`
- **WHEN** a matching push or pull request occurs
- **THEN** the representative Linux workflow runs from that directory and the commit receives the result and logs

#### Scenario: Forgejo overrides

- **GIVEN** both `.forgejo/workflows` and `.github/workflows` exist
- **WHEN** an event matches workflows in both directories
- **THEN** only the Forgejo directory supplies workflows and the GitHub copy does not run a second time

### Requirement: Linux workflow compatibility

Forgejo Actions SHALL provide tested Linux amd64 environments for `ubuntu-latest` and `ubuntu-24.04` with checkout, JavaScript and composite actions, same-repository reusable workflows, shell steps, matrices, service containers, cache and artifact exchange.

#### Scenario: Representative build

- **WHEN** a workflow checks out a private commit, uses a pinned setup action, runs a local composite action and tests against a service in a matrix
- **THEN** all expected matrix jobs run against that commit, each reports its outcome and a dependent job can download and verify the uploaded artifact
- **AND** a fresh job on the same runner pod restores the exact key saved by the first job and verifies its contents
- **AND** a cold run after pod replacement succeeds by rebuilding the cache

#### Scenario: Same-repository reusable workflow

- **WHEN** a caller uses a local `workflow_call` workflow with a boolean input set first to false and then to true
- **THEN** the called workflow takes the expected branch each time and a dependent job verifies the corresponding output through `needs`
- **AND** a missing or incorrect output fails the check
- **AND** the compatibility record distinguishes the original GitHub path from any tested change to the caller or workflow location

#### Scenario: Hosted runner requirement

- **WHEN** a Linux step requires `runner.environment == 'github-hosted'`
- **THEN** the compatibility record identifies that requirement as needing adaptation even on a matching Ubuntu label
- **AND** the runner never claims GitHub-hosted status to pass the check

#### Scenario: Compatibility limits

- **WHEN** a migration check encounters a GitHub-specific API, unsupported permission semantics or an unavailable operating system
- **THEN** the operator can identify the affected step and required adaptation in the compatibility record
- **AND** a skipped, queued or failed job cannot count as a successful compatibility test

### Requirement: Docker and Buildx

Trusted jobs SHALL have a working Docker engine and Buildx inside Kubernetes, including support for starting containers from the images they build.

#### Scenario: Build and execute

- **WHEN** an Ubuntu job runs a Docker-based action, builds an image with Docker and loads a second image into the same engine with Buildx
- **THEN** it can run both images, verify their responses and inspect the resulting image metadata
- **AND** a failing container test fails the job

#### Scenario: HTTP probe from the workflow

- **GIVEN** a native amd64 image serving a health endpoint on container port 9579
- **WHEN** a job publishes that port on a random loopback port and requests the reported address from the job shell
- **THEN** the compatibility record shows whether the unchanged request reaches the expected service
- **AND** if it fails, a tested workflow adaptation must reach that service from the job without exposing it to the LAN, and the record marks the original step as requiring changes

#### Scenario: Registry round trip

- **WHEN** a trusted workflow authenticates to the owner's private Forgejo registry and pushes a uniquely tagged Buildx result
- **THEN** a clean pull by digest runs the expected image and the logs contain no registry credentials

### Requirement: Trusted runner boundary

The runner SHALL serve only trusted personal repositories and run at most one job at a time. Only its Docker sidecar may be privileged at the Kubernetes level. The runner SHALL operate without host mounts, a node runtime socket, Kubernetes credentials or access to the Forgejo data claim.

#### Scenario: Out-of-scope workflow

- **WHEN** a workflow comes from outside the approved owner scope or an unapproved external contributor
- **THEN** it cannot automatically run on the privileged runner or receive repository secrets

#### Scenario: Concurrent submissions

- **WHEN** two eligible jobs are submitted together
- **THEN** only one uses the Docker engine at a time and the other waits
- **AND** the second job starts only after the first job's workspace and Docker resources have been cleared

### Requirement: Runner registration after database recovery

After a production database restore or rollback, the operator SHALL reconcile runner access with the intended enrollment before reopening client routes. Superseded registrations SHALL remain unusable.

#### Scenario: Restored registration is missing or obsolete

- **GIVEN** the owner has commissioned a runner and the backup predates enrollment, rotation or revocation
- **WHEN** the server returns privately with polling disabled
- **THEN** only one fresh owner-scoped registration is eligible, its credentials are delivered together and old credentials are rejected before client access resumes
- **AND** after the operator reviews pending work and restores access, one runner completes a disposable job

#### Scenario: Registration cannot be verified

- **WHEN** an unexpected runner can serve the owner or the replacement credentials cannot be verified
- **THEN** client routes stay withdrawn and polling remains disabled until the discrepancy is resolved

#### Scenario: Hosting without a runner

- **WHEN** the intended deployment has no commissioned runner
- **THEN** recovery leaves no eligible registration or poller and Git can resume independently

### Requirement: Cleanup between jobs

The runner SHALL automatically verify a clean workspace and private Docker engine before accepting each job, including after process restarts. The separate Actions cache may survive between jobs on the same pod.

#### Scenario: Job interrupted with work queued

- **GIVEN** job A leaves a checkout, running container, named volume, network, image and Buildx builder while job B waits
- **WHEN** A succeeds, fails, is cancelled or loses its runner process
- **THEN** B's first step sees none of A's workspace or Docker resources, even if A's cleanup steps never ran

#### Scenario: Cleanup cannot be verified

- **WHEN** the runner cannot identify its private engine, complete cleanup or verify the result
- **THEN** it reports the failure and leaves the next job unclaimed until a clean environment is verified
- **AND** it never cleans a different daemon or relies on manual intervention to block the next job

#### Scenario: Docker restarts while the runner waits

- **WHEN** the sidecar restarts independently while the runner is waiting for work
- **THEN** the old poller stops and no job can run on the replacement engine until its identity, readiness and cleanup have been verified again

#### Scenario: Runner replacement

- **WHEN** the runner is released after planned pod replacement with the same server database
- **THEN** its Docker state and workspace are disposable, a single poller reconnects and a new job succeeds without re-registration
- **AND** Git hosting stays available and other pods cannot connect to a Docker API over the network
