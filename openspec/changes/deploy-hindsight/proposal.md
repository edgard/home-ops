# Proposal

## Why

Hermes needs durable personal memory across sessions and workstation recovery. A production Hindsight service gives the operator independent control over access, availability and recovery.

## What Changes

- Deploy the official Hindsight API and embedded worker with dedicated persistent pgvector storage.
- Route every path and method on the existing private HTTPS hostname to the API with one catch-all rule, including bank administration. Remove gateway bank filtering and keep the UI disabled.
- Keep native tenant bearer checks for protected operations and token-free access to docs, schema, metrics and health. Leave model and worker settings unchanged.
- Include credential rotation, monitoring, restore proof and rollback in production acceptance.

## Capabilities

### New Capabilities

- `hindsight` — private, recoverable personal memory for Hermes.

### Modified Capabilities

## Impact

Adds `apps/selfhosted/hindsight`, ESO mappings, private routing, alert inventory, backup coverage and wiki guidance. Existing platform contracts apply unchanged. OpenAI processing shares Karakeep’s billing credential. Hermes profiles, sessions and historical data remain untouched.
