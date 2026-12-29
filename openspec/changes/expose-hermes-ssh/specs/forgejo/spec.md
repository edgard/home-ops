## MODIFIED Requirements

### Requirement: Private enrollment and access

Forgejo SHALL restrict repository access to authenticated, authorized users on the LAN or tailnet. Installation and account creation SHALL remain under operator control.

#### Scenario: First access

- **WHEN** an anonymous client visits the service during first startup or after a restart
- **THEN** the client cannot claim the administrator account, use the installer, register, browse private content or fetch a private repository

#### Scenario: Personal repository

- **WHEN** the owner signs in at `https://git.edgard.org` and creates a repository with the default settings
- **THEN** the new repository is private and the displayed HTTPS clone URL uses `git.edgard.org` and the SSH clone URL uses `git-ssh.edgard.org` on port 22
- **AND** the deployment publishes no public ingress for the service

### Requirement: Git transports

The owner SHALL be able to clone, fetch and push a private repository over HTTPS and key-authenticated SSH from the LAN and authorized Tailscale clients.

#### Scenario: Round trip between clients

- **WHEN** the owner pushes a commit and tag over SSH from the LAN, clones over HTTPS from the tailnet and pushes a second commit over HTTPS
- **THEN** a subsequent SSH fetch sees both commits and the tag with the original object IDs
- **AND** the advertised SSH URL works on the LAN without a custom client port mapping

#### Scenario: Unauthorized access

- **WHEN** a client attempts Git access with an unregistered SSH key or invalid HTTPS credential
- **THEN** Forgejo denies both read and write access
- **AND** tailnet clients outside the owner grant cannot reach the SSH listener

## ADDED Requirements

### Requirement: Dedicated LAN Git SSH

Forgejo SHALL offer only key-authenticated Git SSH on 192.168.1.242:22
during normal service and preserve its existing host identity and transports.

#### Scenario: Parallel access

- **WHEN** an authorized LAN user clones, pushes and fetches by dedicated IP or supported private A record `git-ssh.edgard.org`
- **THEN** the host key and refs match `git.edgard.org:22` and an unregistered key is rejected
- **AND** existing Gateway SSH remotes and HTTPS clones on `git.edgard.org` continue to work

#### Scenario: Manual Gateway fallback

- **WHEN** the LAN alias is unavailable or the owner connects from the tailnet alone
- **THEN** manually selecting `git@git.edgard.org:owner/repo.git` reaches the same host key and refs via 192.168.1.241:22
- **AND** tailnet SSH remains owner-only with no advertised route to 192.168.1.242

#### Scenario: Exposure boundary

- **WHEN** clients check the dedicated address during service
- **THEN** LAN clients cannot connect to HTTP, HTTPS, 3000 or 2222 there
- **AND** primary pod HTTP health checks and internal Git callbacks succeed
- **AND** no public DNS, public access or new routed tailnet access is provided

#### Scenario: Secondary interface isolation

- **WHEN** traffic arrives on a secondary interface, even for the primary Pod address
- **THEN** only LAN IPv4 TCP 22 and tracked replies to 192.168.1.242 are admitted; IPv6 and forwarding are blocked
- **AND** filter installation failure prevents server startup without granting the server network administration privileges

#### Scenario: Withdraw service

- **WHEN** the server is held, enrolling, verifying, in private mode or in a restore drill
- **THEN** no dedicated LAN endpoint is active and any server listeners are loopback-only
- **AND** private and drill checks retain loopback HTTP 3000 and SSH 2222 with the original host identity
