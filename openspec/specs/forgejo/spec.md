# forgejo Specification

## Purpose

Give the owner a private, recoverable home for personal Git repositories on the homelab.

## Requirements

### Requirement: Private enrollment and access

Forgejo SHALL restrict repository access to authenticated, authorized users on the LAN or tailnet. Installation and account creation SHALL remain under operator control.

#### Scenario: First access

- **WHEN** an anonymous client visits the service during first startup or after a restart
- **THEN** the client cannot claim the administrator account, use the installer, register, browse private content or fetch a private repository

#### Scenario: Personal repository

- **WHEN** the owner signs in at `https://git.edgard.org` and creates a repository with the default settings
- **THEN** the new repository is private and the displayed clone URLs use the private hostname
- **AND** the deployment publishes no public ingress for the service

### Requirement: Private container packages

Only the owner SHALL be able to pull personal container packages from Forgejo. Package privacy SHALL be verified independently of repository visibility.

#### Scenario: Another account can sign in

- **GIVEN** a private owner profile and an image that the owner can pull by digest
- **WHEN** an anonymous client and a different authenticated non-admin account each attempt to pull the same image
- **THEN** both are denied access to the manifest and image contents

### Requirement: Git transports

The owner SHALL be able to clone, fetch and push a private repository over HTTPS and key-authenticated SSH from the LAN and authorized Tailscale clients.

#### Scenario: Round trip between clients

- **WHEN** the owner pushes a commit and tag over SSH from the LAN, clones over HTTPS from the tailnet and pushes a second commit over HTTPS
- **THEN** a subsequent SSH fetch sees both commits and the tag with the original object IDs
- **AND** the advertised SSH URL works without a custom client port mapping

#### Scenario: Unauthorized access

- **WHEN** a client attempts Git access with an unregistered SSH key or invalid HTTPS credential
- **THEN** Forgejo denies both read and write access
- **AND** tailnet clients outside the owner grant cannot reach the SSH listener

### Requirement: Recoverable repository state

Forgejo SHALL preserve repository contents, Git LFS objects, account and issue metadata, attachments, SSH host identity and the ability to decrypt stored credentials through restart and recovery.

#### Scenario: Restart

- **WHEN** the server pod is replaced after a push
- **THEN** the same account can sign in and fetch the same refs with the previously trusted SSH host key

#### Scenario: Restore rehearsal

- **WHEN** the operator restores a verified backup and its matching keys to an isolated instance
- **THEN** a fresh private clone passes Git integrity checks, matches the recorded refs and downloads the expected LFS bytes
- **AND** the restored issue and attachment match their recorded contents
- **AND** the SSH host key matches and a disposable Actions secret can be used without revealing its value
- **AND** restored automation cannot contact production runners or trigger external side effects

#### Scenario: Isolation cannot be proven

- **WHEN** the verifier cannot prove that only loopback communication is possible before starting a restored instance
- **THEN** the drill stops with the restored server and automation offline and without granting the drill access to the workload vault

### Requirement: Recovery key verification

Every recovery point SHALL identify the server keys needed to use its data. Production startup SHALL verify the selected data and key identities before opening the database for writes. Only explicit initial enrollment may establish a new identity.

#### Scenario: Incorrect nonempty key

- **GIVEN** an older backup and a populated but different current encryption key
- **WHEN** the operator attempts recovery or the server restarts with that key
- **THEN** startup stops before data changes or traffic is served, without generating a replacement identity or disclosing the key
- **AND** the runner stays withdrawn during recovery until the matching key and a successful server check are confirmed

#### Scenario: Missing recovery input

- **WHEN** the selected volume, recovery record, server identity or any required key is absent or unverifiable
- **THEN** recovery stops before accepting writes and cannot fall back to first installation

### Requirement: Server version changes

Forgejo SHALL follow the repository's existing dependency update policy. A major upgrade SHALL require a verified backup taken with writers stopped. An incompatible downgrade SHALL leave the newer database intact.

#### Scenario: Routine update

- **WHEN** a patch or minor server update passes the normal automated checks and merges
- **THEN** GitOps can roll it out without a manual hold or separate approval
- **AND** scheduled backups and missing-upload alerts continue to cover the claim

#### Scenario: Major upgrade

- **WHEN** the operator prepares a reviewed major release
- **THEN** the new version stays offline until a completed backup from the current maintenance hold is verified against the source volume, previous server version and recovery keys
- **AND** a missing, failed or mismatched backup blocks the upgrade

#### Scenario: Automatic rollback encounters a newer schema

- **WHEN** an automatically merged rollback selects a server that cannot read the database version
- **THEN** startup fails without downgrading the schema or accepting traffic and the operator can detect the outage
- **AND** recovery uses a compatible server or a verified matching server and data restore under maintenance

### Requirement: Maintenance and rollback

GitOps SHALL keep withdrawn components stopped across reconciliation and preserve the server claim and key references during maintenance and rollback.

#### Scenario: Runner withdrawal

- **WHEN** the runner is withdrawn and GitOps reconciles again
- **THEN** no runner pod returns or accepts work and Git remains available

#### Scenario: Server maintenance

- **WHEN** both workloads are withdrawn for a backup, major upgrade or data restore and GitOps reconciles again
- **THEN** neither workload returns, no writer uses the claim, and the original claim UID, backing volume and key references remain unchanged
- **AND** the operator can restore a compatible server and data version, verify it privately and reconcile runner access before restoring client routes and finally resuming any commissioned runner

### Requirement: Operational visibility and independence

The operator SHALL be able to detect a Forgejo outage or backup gap and recover the cluster without access to Forgejo.

#### Scenario: Failed service or missing upload

- **WHEN** the private HTTP probe fails persistently or a scheduled upload for the Forgejo claim is missing
- **THEN** existing monitoring identifies the affected service or backup gap

#### Scenario: Cold start

- **WHEN** Forgejo and its runner are both unavailable
- **THEN** bootstrap, Argo CD deployment inputs and the recovery procedure remain accessible independently of either service
