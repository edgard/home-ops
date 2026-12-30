# Proposal

## Why

Exhausted metered quota blocks completion of existing memory work. The operator approved moving only LLM processing to Hindsight 1.4.1 native `chatgpt` using its own plan OAuth grant.

## What Changes

- Use one global provider across all stages. Remove the Reflect provider override and Hindsight’s metered key delivery. Preserve model pins, reasoning, limits, English output, extraction errors, disabled tracing and local retrieval.
- Protect writable OAuth state separately from PostgreSQL. Enrol exclusively with a temporary helper. Require noninteractive validation and durable refresh before startup.
- Park submissions and replace only the single Recreate API during a safe quota retry window. Keep its hostname-based embedded worker. Defer stable identity to a separate change after consolidation completes.
- Verify authentication, the original retry and consolidation progress. Cover re-enrolment, API-independent fenced recovery and separately approved metered rollback.

## Capabilities

### New Capabilities

- `hindsight` — private, recoverable personal memory for Hermes.

### Modified Capabilities

## Impact

Affects Hindsight API settings, its ExternalSecret, storage, backup checks and operator guidance. Preserve CPU, private catch-all ingress, tenant authentication, monitoring, PostgreSQL, queue and other consumers. No client changes, data migration, replay or backfill.
