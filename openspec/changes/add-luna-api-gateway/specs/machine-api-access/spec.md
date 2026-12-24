# Machine API access

## Purpose

Let approved machine clients perform selected operations without granting general access to homelab services or backend credentials.

## ADDED Requirements

### Requirement: Fail-closed publication
Production SHALL remain disabled until tunnel routing and hardening checks, safe client credential delivery, scheduled authentication, backend availability and explicit activation approval are confirmed. Publication SHALL preserve existing internal routes and require no inbound firewall opening.

#### Scenario: Missing prerequisite
- **WHEN** the backend is absent or a prerequisite cannot be demonstrated
- **THEN** no production request can reach the backend, including after reconciliation or recovery

### Requirement: Fixed tunnel transport
The hardened connector SHALL forward Internet traffic only to the dedicated TLS listener, without private routing or caller-selected destinations. Each API hop SHALL verify peer certificates and names. The origin and adapter SHALL reject direct bypass.

#### Scenario: Tunnel destination confinement
- **WHEN** an Internet client attempts to select a LAN, Kubernetes, internal gateway, adapter, management or unrelated service destination
- **THEN** the tunnel cannot forward the request to that destination

#### Scenario: Connector hardening
- **WHEN** the connector pod is rendered
- **THEN** it runs non-root with a read-only root, RuntimeDefault seccomp, no capabilities, privilege escalation, host networking or mounted service account token

#### Scenario: Bypass or bad certificate
- **WHEN** a request bypasses its trusted caller or a peer presents an untrusted or mismatched certificate
- **THEN** the operation fails without plaintext fallback or backend access

### Requirement: Independent client authorization
Each client SHALL use independently revocable credentials on every request. Both edge and origin SHALL enforce the approved client and application boundary. Luna SHALL receive neither backend nor infrastructure credentials.

#### Scenario: Invalid identity
- **WHEN** credentials are missing, invalid or revoked at the edge, or the origin receives a forged, expired or wrong-audience assertion
- **THEN** no backend operation occurs

#### Scenario: Independent revocation
- **WHEN** one test identity is revoked
- **THEN** it loses access while another authorized test identity retains only its own grants

### Requirement: Exact operation grants
Only GET and POST at `https://api.edgard.org/openparcels/api/v1/parcels` SHALL be available to Luna after activation. Each SHALL map only to the same method at `/api/v1/parcels`. Additional APIs SHALL require separate approval.

#### Scenario: Unapproved request
- **WHEN** a request uses another host, path, method, query, method override or ambiguous path encoding
- **THEN** it is denied without forwarding to a backend

### Requirement: Parcel operations
The adapter SHALL use a dedicated non-admin read/write bearer token. GET SHALL return only tracking numbers for deduplication. POST SHALL accept only a JSON object with tracking_number (4–64 characters), direction (receiving or sending) and label (string up to 120 characters), within 4 KiB.

#### Scenario: Authorized read
- **WHEN** Luna lists parcels and the upstream response spans pages
- **THEN** the result includes tracking numbers across pages including archived parcels without disclosing unrelated fields

#### Scenario: Valid creation
- **WHEN** a validated number is absent after a complete lookup
- **THEN** a single POST sends only the three approved fields using server-side credentials

#### Scenario: Unsafe creation
- **WHEN** validation fails, a duplicate exists or the lookup is incomplete
- **THEN** no upstream POST occurs

### Requirement: Bounded and private operation
Each approved operation SHALL have an independent rate limit. Access logs and diagnostic outputs SHALL exclude credentials, headers, query strings, raw paths, payloads and parcel identifiers.

#### Scenario: Excess requests
- **WHEN** one operation exceeds its configured budget
- **THEN** excess requests receive HTTP 429 before backend execution without exhausting the other operation's budget

#### Scenario: Sensitive input
- **WHEN** requests containing synthetic sensitive markers succeed or fail
- **THEN** operator-visible logs and evidence contain none of those markers
