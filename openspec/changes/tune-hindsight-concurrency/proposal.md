# Tune Hindsight concurrency

## Why

A single consolidation call can leave other LLM capacity idle while work
queues up. Allow more consolidation calls to overlap while keeping a shared
limit on provider demand.

## What Changes

- Raise the global LLM limit from 4 to 5 and consolidation from 1 to 4.
- Keep Retain at 1 and Reflect at 2. All stages share the global limit.
- Require an idle queue for both rollout and rollback.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hindsight` changes the simultaneous demand limits in Personal memory.

## Impact

Only two API environment values change in `apps/selfhosted/hindsight/values.yaml`.
Replacing the single API briefly interrupts service and restarts its embedded
worker. Provider settings, models, timeouts, resources and storage stay unchanged.
