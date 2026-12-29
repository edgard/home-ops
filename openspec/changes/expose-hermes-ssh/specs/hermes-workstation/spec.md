## ADDED Requirements

### Requirement: Dedicated LAN workstation SSH

Hermes SHALL expose only key-authenticated guest SSH on 192.168.1.243:22
to the LAN while retaining the existing private guest and cluster paths.

#### Scenario: Operator connects

- **WHEN** an authorized LAN operator connects by dedicated IP or supported private A record `hermes-ssh.edgard.org`
- **THEN** the operator reaches the same workstation with the independently verified guest host key
- **AND** a pin mismatch stops authentication and root, password and unauthorized keys cannot sign in

#### Scenario: LAN isolation after restart

- **WHEN** the guest starts with the LAN interface
- **THEN** LAN ingress cannot reach the Webapp on 9120, display, development servers or forwarded workloads
- **AND** no public DNS, public access or new routed tailnet access is provided
- **AND** the primary default route, cluster and ordinary DNS, trusted HTTPS proxy path at `https://hermes.edgard.org` and cluster administration still work

#### Scenario: Dedicated access unavailable

- **WHEN** the LAN attachment or alias is withdrawn while the primary guest network is healthy
- **THEN** the operator can still use SSH through kubectl Service forwarding and owner-only guest tailnet SSH with the same host pin
- **AND** Gateway SSH continues to serve Forgejo
