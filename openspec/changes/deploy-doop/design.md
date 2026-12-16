# Design

## Context

Doop v0.19.0 supplies a Dockerfile and Compose stack but no official server image. It uses Node 26, Chromium and a Bun lockfile. Authentication allows registration by default, uploaded bytes live outside PostgreSQL and the server keeps live rooms in memory.

## Goals / Non-Goals

Support one private instance and the same HTTPS origin for browser, WS and MCP. Exclude public publishing, paid integrations, public DNS and changes to shared proxy policy.

## Decisions

- Use the existing app chart with one Recreate pod. Run the upstream PostgreSQL major as a native sidecar on loopback. A separate network service would expose a database port unnecessarily. Give Doop a database owner role without cluster administration rights.
- Use one retained appdata claim with separate subdirectories. A single CSI snapshot captures uploads and the database at the same instant. This gives crash recovery, without claiming application-level consistency.
- Build the verified release from its pinned archive and frozen lock in unprivileged initialization, separate from credentials and durable data. Use versioned Bun, Node and Chromium images. This avoids a new registry credential and an unofficial binary. Match upstream production dependencies and serve the client from the same process.
- Disable signup and publishing in the server before it listens. A domain allowlist alone cannot prove mailbox ownership without SMTP. Suppress mail fallback logging. Use the existing read-only ESO store for service keys and the server's own account API locally for initial enrollment. Keep the user's password out of the workload configuration.

## Risks / Trade-offs

- Pod creation needs access to upstream source and package registries. Verify the archive hash and fail on unexpected privacy policy code. Repeat the smoke test on upgrades.
- Opaque media URLs can be fetched on the private network by anyone holding them. Keep them private.
- PostgreSQL and application migrations can prevent downgrades. Preserve a matching snapshot and encryption keys.

## Migration Plan

Provision the vault fields before releasing the application. Validate rendered resources, merge through the protected branch and check reconciliation, backup, sign-in, WS and MCP. To withdraw service, remove the route and stop the pod through GitOps, retaining the claim. Restore to a fresh claim with compatible binaries before switching back if schema compatibility is uncertain.
