# Hindsight LLM concurrency

## Context

Consolidation currently runs one LLM call at a time. Raising its ceiling
to four under the previous global limit would let it occupy every slot.

## Goals / Non-Goals

Allow concurrent consolidation while retaining capacity for other stages.
Keep the existing worker, queue, provider and data lifecycle. This change
introduces no scheduling guarantees or additional replicas.

## Decisions

Set `HINDSIGHT_API_LLM_MAX_CONCURRENT` to 5 and
`HINDSIGHT_API_CONSOLIDATION_LLM_MAX_CONCURRENT` to 4. Stage limits
reserve no slots. When four consolidation calls run, Retain and Reflect
compete for the one remaining slot even though their individual limits
are one and two. Raising the global limit alone would leave consolidation
serial.

## Risks / Trade-offs

Higher demand may trigger throttling or delay interactive calls. Watch
aggregate queue progress, retries and provider throttling after resuming
submissions. A ready API alone cannot establish worker progress.

## Migration Plan

1. For rollout and rollback, park all submitters, including direct clients,
   before merge triggers automatic reconciliation. Replacing the single
   Recreate API during a claim can strand work owned by the outgoing worker.
2. Immediately before merge and continuously through outgoing worker exit,
   use fresh read-only database aggregates across all banks. Require zero
   pending (including scheduled retries), processing or claimed operations.
   Hold on new work or uncertain evidence. Keep submissions parked and
   preserve queue state without manual edits or replay.
3. Before resuming, verify Argo CD is Synced and Healthy, one API is ready,
   the effective limits match the intended revision, and the database pod
   and both PVC bindings are unchanged.
4. If throttling increases or progress regresses, restore only the global
   and consolidation limits to 4 and 1 by PR. Repeat the same idle gate
   and acceptance checks for rollback.
