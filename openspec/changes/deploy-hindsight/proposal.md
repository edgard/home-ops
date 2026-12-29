# Proposal

## Why

Hermes needs durable personal memory across sessions and workstation recovery. Stage-specific OpenAI API settings keep frequent extraction at low reasoning effort and reserve medium effort for combining facts and answering questions.

## What Changes

- Deploy the official Hindsight API and embedded worker with dedicated persistent pgvector storage.
- Route every path and method on the existing private HTTPS hostname to the API with one catch-all rule, including bank administration. Remove gateway bank filtering and keep the UI disabled.
- Keep native tenant bearer checks for protected operations and token-free access to docs, schema, metrics and health.
- Supersede shared-only Luna with the approved OpenAI API configuration. Use `gpt-6-luna` (low) by default and for Retain, `gpt-6.2-sol` (medium) for consolidation and `openai-responses` with `gpt-6.3-astra` (medium) for Reflect. Exclude Codex.
- Require English output, explicit time and concurrency limits, visible extraction failures and disabled LLM tracing. Raise API and PostgreSQL CPU requests in the same rollout without changing CPU limits. Preserve CPU-local BGE-M3, local reranking, embedded worker, startup authentication, queue, storage and ingress.
- Include credential rotation, monitoring, restore proof and rollback in production acceptance.

## Capabilities

### New Capabilities

- `hindsight` — private, recoverable personal memory for Hermes.

### Modified Capabilities

## Impact

Adds `apps/selfhosted/hindsight`, ESO mappings, private routing, alert inventory, backup coverage and wiki guidance. Existing platform contracts apply unchanged. OpenAI processing shares Karakeep’s billing credential. Hermes profiles, sessions and historical data remain untouched.
