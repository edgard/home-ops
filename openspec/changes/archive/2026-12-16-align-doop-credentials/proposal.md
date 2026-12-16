# Proposal

## Why

Grouping the canvas service keys in a Secure Note makes them harder to find and maintain alongside other workload passwords.

## What Changes

- Give each service value its own named Password item in the Homelab vault, preserving existing key material.
- Update the Doop references and maintenance guidance. Keep personal sign-in separate.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `private-design-canvas` adds the workload password convention to service credential management.

## Impact

Only Doop's vault entries, ExternalSecret sources and corresponding documentation change.
