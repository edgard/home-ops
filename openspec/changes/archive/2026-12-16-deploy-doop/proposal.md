# Proposal

## Why

Design work needs a private canvas that a browser and an authorized MCP client can edit together. Running Doop in the homelab keeps canvases and uploads within the existing recovery process.

## What Changes

- Deliver Doop and dedicated PostgreSQL through Argo CD with bounded resources, private HTTPS and a monitored health endpoint.
- Close registration and public sharing from first boot. Keep user credentials separate from service secrets and omit model and mail providers.
- Protect canvas state and uploaded files together and document access, verification and recovery.

## Capabilities

### New Capabilities

- `private-design-canvas` covers authenticated browser, WebSocket and MCP access to durable design files.

### Modified Capabilities

None.

## Impact

Adds one selfhosted application, a Homelab vault item, service discovery and an eligible appdata volume. Uses the existing Gateway, ESO, Grafana and Velero policies.
