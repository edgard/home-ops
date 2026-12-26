# Spec Delta

## Purpose

Provide one persistent, remotely accessible Linux workstation where Hermes and the operator can use desktop applications and work on projects together.

## ADDED Requirements

### Requirement: Persistent workstation

The homelab SHALL host one hardware-accelerated Debian 13 amd64 workstation on the existing Talos SSD and preserve it across routine reconciliation, client disconnects and restarts.

#### Scenario: Operator goes offline

- **WHEN** the operator disconnects during a background job
- **THEN** the gateway and job continue independently of the client and the operator can retrieve the result on reconnect

#### Scenario: Normal restart

- **WHEN** a commissioned workstation restarts after guest or node maintenance
- **THEN** one gateway returns without a graphical login and the same user files, installed tools, project changes and scheduled tasks remain available

#### Scenario: Maintenance hold

- **WHEN** the operator requests a persistent maintenance stop through desired state
- **THEN** reconciliation leaves the guest stopped and retains its disk until explicitly released

### Requirement: Private interactive access

The workstation SHALL support authenticated desktop, mobile and shell access from authorized private clients without public listeners for the workstation.

#### Scenario: Switch clients

- **WHEN** the operator starts a conversation on the Mac and connects from the phone
- **THEN** both clients reach the same gateway and conversation and the Mac can open the same project files over SSH

#### Scenario: Unauthorized access

- **WHEN** a public client or an unauthorized identity attempts to connect
- **THEN** it cannot operate the gateway, SSH session, browser or display

### Requirement: Separate ChatGPT sessions

Hermes and Codex CLI SHALL use their own ChatGPT login flows and retain independent credentials without automatic borrowing, copied tokens or fallback to API billing.

#### Scenario: Both tools enrolled

- **WHEN** the operator completes both sign-ins and restarts the gateway
- **THEN** each client can use its own session from the workstation and report authentication status without disclosing tokens

#### Scenario: Missing authorization or exhausted allowance

- **WHEN** one tool cannot sign in, refresh or continue under the plan
- **THEN** it reports the affected operation and required user action without adopting the other session, changing provider or starting a paid fallback

### Requirement: Shared browser and desktop

Hermes SHALL operate a visible Linux desktop with a persistent browser profile and installed applications. The operator SHALL be able to take control and return it.

#### Scenario: Interactive sign-in

- **WHEN** the operator takes over a browser task to complete a test login
- **THEN** Hermes browser and computer-use actions pause until handback and resume in the same authenticated profile
- **AND** a valid persistent test cookie remains available after browser and guest restart

#### Scenario: Cross-application workflow

- **WHEN** Hermes downloads a sample document, opens it in a graphical office application and saves an edit
- **THEN** the operator can reopen the saved result from the same guest after disconnecting

### Requirement: Delegated development

The workstation SHALL let Hermes delegate to Codex CLI from the running gateway, build and test Linux projects locally and share a checkout with the operator.

#### Scenario: Parallel work

- **WHEN** two independent tasks use the same test repository
- **THEN** they receive distinct branches and worktrees and neither overwrites the other's uncommitted changes
- **AND** the operator can inspect the resulting diff over SSH before publication

#### Scenario: Test a running application

- **WHEN** a delegated change starts a local containerized test application
- **THEN** the agent can verify it in the guest browser, report test results and stop its test resources without requiring the laptop or cluster administration

### Requirement: Recoverable guest state

The workstation SHALL provide a daily, independently monitored recovery point on ZFS with verifiable offsite replication and a documented restore path to a fresh guest.

#### Scenario: Stale or incomplete capture

- **WHEN** the export is stale, partial, corrupt, missing or changes during transfer
- **THEN** the capture fails without claiming new coverage and existing valid recovery points remain available
- **AND** a different workstation's snapshot cannot satisfy the freshness requirement

#### Scenario: Boot SSD loss

- **WHEN** the operator rebuilds Debian and restores a verified backup
- **THEN** conversations, memories, skills, saved documents, schedules, branches and uncommitted project files can be recovered
- **AND** restored routines stay paused until the operator verifies identity, signs in again and confirms a single active gateway

#### Scenario: Degraded operation

- **WHEN** the VM is expected to run but guest health, gateway or backup signals fail or disappear
- **THEN** monitoring identifies the affected service or missing evidence even if GitOps reports a successful sync
