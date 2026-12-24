# Proposal

## Why

Luna needs narrowly scoped parcel operations over Internet HTTPS without a VPN, inbound ports or access to internal ingress. A reusable gateway lets each future integration require separate approval without giving Luna general network access.

## What Changes

- Plan a separate, default-deny API entry point using Cloudflare Access and Tunnel, existing Envoy Gateway and cert-manager controllers, and a hardened fixed-origin connector.
- Require independently revocable client identities, verified TLS, origin authentication, route limits and metadata-only logs.
- Permit only parcel lookup and creation through a constrained adapter when Open Parcels is deployed. Keep production off pending tunnel routing checks, safe credential handoff and validation.
- Exclude mailbox processing, deploying Open Parcels itself, CNI migration, paid services without approval and changes to existing routes.

## Capabilities

### New Capabilities

- `machine-api-access`: Authorization, tunnel routing, credential boundaries and operation contracts for approved Internet clients.

### Modified Capabilities

None. Existing credential delivery and GitOps ownership requirements remain in force.

## Impact

Future changes affect Cloudflare OpenTofu configuration, Argo CD workloads, External Secrets mappings, network controls and operator documentation. No production endpoint, infrastructure mutation or vault access is part of planning.
