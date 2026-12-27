## ADDED Requirements
### Requirement: Read-only database admission
Every existing-data startup and restore verifier SHALL establish integrity and compatible Forgejo schema from committed SQLite state including WAL before migration, writes or serving, without modifying source files.
#### Scenario: No rehearsal fixture
- **WHEN** both probe inputs declare absence
- **THEN** skip only the disposable secret test and reject unrelated, corrupt, incomplete or incompatible databases including defects visible only in WAL
### Requirement: Enrollment target and key continuity
Enrollment SHALL verify the exact isolated Pod and its staged six key digests against independently selected versions before any persistent initialization.
#### Scenario: Substitution during enrollment
- **WHEN** Pod UID, image, command, mounts, bootstrap, privileges or container inventory differ or a projected key changes before staging
- **THEN** abort before creating host keys, database or identity record and disclose no key material
### Requirement: Fenced recovery release
Restored services SHALL remain isolated until the operator reconciles revived access and side effects with independent current intent.
#### Scenario: Isolated network already blocks traffic
- **WHEN** the recovery site cannot reach ordinary baseline targets
- **THEN** require positive controlled reachability before proving IPv4, IPv6 and DNS blocking with working loopback or refuse startup
#### Scenario: Production baseline is incomplete
- **WHEN** the operator lacks an independent pre-loss inventory of identities, revocations, hooks and pending work or cannot prove the private server is network-fenced
- **THEN** withhold production release and never treat restored state as its own baseline
#### Scenario: Older production state returns
- **WHEN** live or cold restore or rollback revives accounts, sessions, tokens, SSH or deploy keys, runner identities, hooks, integrations or queued deliveries and jobs
- **THEN** keep routes, outbound effects, mail and polling blocked until reviewed, obsolete access is demonstrably revoked and unsafe work is cancelled or quarantined
