# hermes-workstation Specification

## Purpose

Provide one persistent, remotely accessible Linux workstation where Hermes and the operator can use desktop applications and work on projects together.

## Requirements

### Requirement: Persistent workstation

The homelab SHALL host one hardware-accelerated Debian 13 amd64 workstation with a 128 GiB system disk on the Talos SSD and a 512 GiB projects disk on the ZFS HDD pool. Both disks SHALL persist across routine reconciliation, client disconnects and restarts.

#### Scenario: Operator goes offline

- **WHEN** the operator disconnects during a background job
- **THEN** the gateway and job continue independently of the client and the operator can retrieve the result on reconnect

#### Scenario: Normal restart

- **WHEN** a commissioned workstation restarts after guest or node maintenance
- **THEN** one gateway returns without a graphical login and the same user files, installed tools, project changes and scheduled tasks remain available

#### Scenario: Maintenance hold

- **WHEN** the operator requests a persistent maintenance stop through desired state
- **THEN** reconciliation leaves the guest stopped and retains both disks until explicitly released

#### Scenario: Missing projects mount

- **WHEN** the expected projects filesystem is missing or incorrect inside the guest
- **THEN** project work stops without formatting a disk or writing checkouts to the SSD and the operator can still diagnose the issue

### Requirement: Private interactive access

The workstation SHALL support authenticated desktop, mobile and shell access from authorized private clients without public listeners for the workstation.

#### Scenario: Private Webapp origin

- **WHEN** a LAN or routed Tailscale client opens `https://hermes.edgard.org`
- **THEN** the private Gateway terminates TLS and Hermes uses the same hostname for the Nous sign-in callback
- **AND** anonymous clients cannot read conversations and only the registering account can operate the Webapp
- **AND** SSH stays on the guest's private connection and the old Serve mapping is retired after verification

#### Scenario: Dashboard-only sign-in after a rebuild

- **WHEN** the operator provisions a fresh workstation or restores a verified SSD export
- **THEN** the Mac and phone can sign in through the registered dashboard client without enrolling a Nous provider or creating a guest credential on the VM
- **AND** Nous Portal has no permission to use the operator's ChatGPT plan and each direct ChatGPT session remains independent

#### Scenario: Switch clients

- **WHEN** the operator starts a conversation on the Mac and connects from the phone
- **THEN** both clients reach the same gateway and conversation and the Mac can open the same project files over SSH

#### Scenario: Unauthorized access

- **WHEN** a public client or an unauthorized identity attempts to connect
- **THEN** it cannot operate the gateway, SSH session, browser or display
- **AND** an unauthenticated caller inside the cluster cannot use the SSH Service to bypass login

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
- **THEN** Hermes browser and computer-use tools yield control and the operator can hand back the same authenticated profile and ask Hermes to continue
- **AND** a valid persistent test cookie remains available after browser and guest restart

#### Scenario: Cross-application workflow

- **WHEN** Hermes downloads a sample document, opens it in a graphical office application and saves an edit
- **THEN** the operator can reopen the saved result from the same guest after disconnecting

### Requirement: Delegated development

The workstation SHALL let Hermes delegate to Codex CLI from the running gateway, build and test Linux projects locally and share a checkout with the operator.

#### Scenario: Parallel work

- **WHEN** two independent tasks use the same test repository
- **THEN** they receive distinct branches and worktrees on the projects disk and neither overwrites the other's uncommitted changes
- **AND** the operator can inspect the resulting diff over SSH before publication

#### Scenario: Sandbox unavailable

- **WHEN** the coding sandbox cannot start
- **THEN** the task stops with a clear error without retrying with unrestricted access

#### Scenario: Test a running application

- **WHEN** Hermes tests a delegated change using a local containerized application
- **THEN** it can run the test without administrator access, inspect it in the guest browser, report results and stop its resources without the laptop

### Requirement: Recoverable guest state

While commissioned and outside planned maintenance, the workstation SHALL provide a daily, monitored recovery point for selected SSD state on ZFS with verifiable offsite replication. Backups SHALL exclude reusable credentials, browser sessions and the entire projects disk.

#### Scenario: Backup exclusions

- **WHEN** a guest with test credentials and a signed-in browser backs up a documents directory containing a saved document and a link to a unique file on the projects disk
- **THEN** the published export, local snapshot and matching offsite copy contain the saved document
- **AND** none contains the test credentials, browser session data, projects file or link into the projects disk

#### Scenario: Stale or incomplete capture

- **WHEN** the export is stale, partial, corrupt, missing or changes during transfer
- **THEN** the capture fails without claiming new coverage and existing valid recovery points remain available
- **AND** a duplicate generation or another workstation's snapshot cannot satisfy the freshness requirement

#### Scenario: Offsite mirror retry

- **WHEN** a successful mirror retry publishes an older recovery point
- **THEN** the newer export remains unconfirmed offsite until its exact generation and content can be verified there

#### Scenario: Boot SSD loss

- **WHEN** the operator rebuilds Debian and restores a verified backup
- **THEN** conversations, memories, skills, saved documents, schedules and sanitized settings can be recovered without overwriting an intact projects disk
- **AND** before re-enrollment neither Hermes nor Codex CLI can use the previous ChatGPT sessions and the browser has no restored login
- **AND** restored routines stay paused until the operator verifies identity, signs in again and confirms a single active gateway

#### Scenario: Projects disk loss

- **WHEN** the operator replaces the projects disk
- **THEN** the SSD state is preserved and the operator can re-clone repositories from their remotes
- **AND** no project files are restored from backup and local-only work may be lost

#### Scenario: Planned maintenance and return

- **WHEN** the operator explicitly places Hermes on maintenance hold beyond the normal backup deadline
- **THEN** only Hermes availability and capture alerts pause, while other workstation checks and offsite replication continue
- **AND** monitoring resumes when the hold ends and reports backup health only after verifying a new export created after restart

#### Scenario: Degraded operation

- **WHEN** the VM is expected to run but guest health, gateway or backup signals fail or disappear
- **THEN** monitoring identifies the affected service or missing evidence even if GitOps reports a successful sync

### Requirement: Dedicated cluster administration

Enrolled Hermes SHALL use guest `kubectl` with a dedicated Kubernetes User
and default `cluster-admin` access. Provisioning SHALL NOT install credentials.

#### Scenario: GitOps reconciles access

- **WHEN** the Hermes application syncs
- **THEN** ClusterRoleBinding `hermes-workstation-admin` binds only User `hermes-workstation` to ClusterRole `cluster-admin`
- **AND** no pod or ServiceAccount receives the grant

### Requirement: Operator-controlled certificate enrollment

The Mac operator SHALL enroll and renew through a fresh client key and certificate
without transferring administrator credentials or using ServiceAccount tokens.

#### Scenario: Enroll after sync

- **WHEN** the operator runs the enrollment command with verified SSH and `admin@homelab`
- **THEN** the CSR requests 90 days from `kubernetes.io/kube-apiserver-client` with CN `hermes-workstation` and no groups in the subject
- **AND** the operator can see the issuer's actual expiry
- **AND** only the dedicated kubeconfig with embedded CA, client key and certificate travels over SSH stdin to `~/.kube/config` owned by `hermes` at mode `0600`
- **AND** context `hermes@homelab` uses `https://kubernetes.default.svc.cluster.local:443` with TLS verification

#### Scenario: Unsafe replacement

- **WHEN** the destination contains unrelated configuration or enrollment fails before installation
- **THEN** the existing configuration remains intact and no private material appears in diagnostics

#### Scenario: Renew or rebuild

- **WHEN** the operator repeats enrollment on the enrolled guest or a rebuilt SSD
- **THEN** Hermes uses fresh credentials and recovery archives contain no kubeconfig or private key

#### Scenario: Withdraw and restore authorization

- **WHEN** GitOps removes the binding and there are no other grants
- **THEN** administrative checks fail even with a valid Hermes certificate
- **AND** the runbook warns that renewal leaves old certificates valid and rebinding the username restores access for all unexpired copies

### Requirement: Auxiliary effort defaults

Fresh Hermes profiles SHALL seed only `auxiliary.free_only: true` under `auxiliary` and leave auxiliary reasoning effort to Hermes task defaults and explicit caller choices. Main chat SHALL default to high without adaptive scoring. Codex CLI and Plan mode SHALL each default independently to high.

#### Scenario: Fresh profile requests

- **WHEN** an auxiliary task runs against the fresh profile
- **THEN** its request uses the same effort behavior as the pinned Hermes release without a task effort setting, including any caller override
- **AND** the main model route and fallback restrictions remain unchanged

### Requirement: Owner-controlled auxiliary migration

Routine provisioning SHALL preserve existing profiles. An owner MAY opt in to removing only confirmed legacy `reasoning_effort: medium` values from the fourteen previously seeded auxiliary tasks. Migration SHALL preserve all other preferences and support selective rollback.

#### Scenario: Mixed owner settings

- **WHEN** the owner selects legacy pins in a profile containing custom task options, other efforts and additional tasks
- **THEN** only selected matching pins and their newly empty task maps disappear
- **AND** free-only routing, unrelated options, plugins and independent Codex settings remain intact

#### Scenario: Repeat or roll back

- **WHEN** the owner repeats the migration with the same selection
- **THEN** no further changes occur
- **AND** rollback restores only removed values without overwriting subsequent owner edits

### Requirement: High main chat effort without scoring

Fresh and migrated Hermes profiles SHALL default main chat to high on ChatGPT `openai-codex/gpt-6.3-astra` via Codex Responses. They SHALL operate without `hermes-adaptive-effort`, Jev, a scorer key or any replacement scorer or provider.

#### Scenario: Fresh workstation

- **WHEN** a new workstation is provisioned
- **THEN** the adaptive plugin is neither installed, enabled nor configured and no scorer credential is requested or provisioned

#### Scenario: Main chat requests

- **WHEN** a main chat turn starts or retries
- **THEN** Hermes uses high unless explicitly overridden and sends no text to an effort scorer

#### Scenario: ChatGPT unavailable

- **WHEN** ChatGPT authorization fails or quota runs out
- **THEN** the operation stops without borrowing Codex credentials, switching providers or falling back to API billing

### Requirement: High Codex defaults

Fresh and owner-migrated Codex configurations SHALL default both `model_reasoning_effort` and `plan_mode_reasoning_effort` to `"high"` while preserving ChatGPT login, model, approval and sandbox settings.

#### Scenario: Independent Codex modes

- **WHEN** a new Codex CLI or Plan mode session starts without an override
- **THEN** its own effort setting defaults to high independently of Hermes and the other mode

### Requirement: Owner-controlled retirement

Routine provisioning SHALL preserve existing profiles. Owners SHALL be able to retire scoring locally without exposing credentials or changing unrelated state.

#### Scenario: Existing profile

- **WHEN** the owner opts into retirement
- **THEN** only the adaptive plugin, its enablement and settings and the local Hermes `TYPESAFE_API_KEY` are removed and the owner sets main chat, Codex CLI and Plan mode to high
- **AND** other plugins, preferences, auxiliary tasks, sessions, schedules, unrelated Codex settings and remote credentials remain unchanged

#### Scenario: Apply owner changes

- **WHEN** the owner changes only Hermes configuration
- **THEN** the gateway can reload configuration
- **BUT** plugin or environment changes require a full gateway restart

#### Scenario: Partial or repeated cleanup

- **WHEN** any retired component is already absent
- **THEN** cleanup skips it and repeating completed cleanup makes no changes
