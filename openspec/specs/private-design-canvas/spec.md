# private-design-canvas Specification

## Purpose

Provide a private design canvas where the browser and authorized automation can work on the same durable design.

## Requirements

### Requirement: Private access

The canvas service SHALL use the homelab HTTPS entry point and require authorization for design access. Self-registration, public canvas links and community publication SHALL remain disabled.

#### Scenario: Fresh instance
- **WHEN** an anonymous client visits the service
- **THEN** the client can reach sign-in and the health check but cannot register, list private designs or connect to MCP without authorization

#### Scenario: Private design
- **WHEN** an owner attempts to publish a canvas or grant access by link
- **THEN** the design remains private

### Requirement: Shared editing

The service SHALL support browser editing, live WebSocket updates and authenticated MCP reads and writes at the same origin without a model provider.

#### Scenario: Client round trip
- **WHEN** a signed-in user creates a canvas and an authorized MCP client adds and reads a frame
- **THEN** the browser receives the update and the frame is present after reopening the canvas
- **AND** revoking the client credential prevents subsequent use

### Requirement: Recoverable state

The service SHALL retain its dedicated database and uploaded files in appdata covered by the homelab backup process. Service keys SHALL come from the approved secret store.

#### Scenario: Replacement
- **WHEN** the application is replaced with the existing volume and credentials
- **THEN** the same account can reopen its saved designs and uploads

#### Scenario: Backup
- **WHEN** a backup of the application completes
- **THEN** the operator can identify the uploaded snapshot covering both the database and assets

### Requirement: Workload passwords

Doop service credentials SHALL have individual Password items in Homelab, tagged `workload` and named with the `doop_` prefix and a descriptive lowercase underscore-separated suffix. A personal login SHALL remain outside that vault.

#### Scenario: Organize existing credentials
- **WHEN** an operator replaces a grouped note with named Password items
- **THEN** the database password, signing secret and encryption keys resolve to their original values without changing sign-in
