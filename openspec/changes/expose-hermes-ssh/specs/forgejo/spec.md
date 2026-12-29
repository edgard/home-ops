## ADDED Requirements

### Requirement: Dedicated LAN Git SSH

Forgejo SHALL offer only key-authenticated Git SSH on 192.168.1.242:22
during normal service and preserve its existing host identity and transports.

#### Scenario: Parallel access

- **WHEN** an authorized LAN user clones, pushes and fetches by dedicated IP or supported private A record `git-ssh.edgard.org`
- **THEN** the host key and refs match `git.edgard.org:22` and an unregistered key is rejected
- **AND** advertised SSH and HTTPS URLs still use `git.edgard.org` and work from LAN and authorized tailnet clients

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
