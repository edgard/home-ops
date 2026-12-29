# Design

## Context

The single-node ApplicationSet auto-syncs and prunes on merge. Chart 1.4.1 defaults include a UI and a floating pgvector image with literal credentials. Its API Service lacks uptime metadata hooks.

## Goals / Non-Goals

Run one production bank (`hermes`) with bounded downtime and independently restorable data. Exclude HA, profile edits, client enrollment, history import and workstation credential changes.

## Decisions

- Use `oci://images.hindsight.ai/charts/hindsight` version `1.4.1`, path `.`, release `hindsight`. Use one Recreate API with embedded worker to avoid duplicate CPU model loads. Disable dedicated workers, controlPlane, postgresql, ingress, gatewayApi and TEI.
- Run a separate single-writer Recreate PostgreSQL workload using a verified digest of `pgvector/pgvector` for PG16, readiness and one standalone RWO `zfs-appdata` PVC for data and WAL. Expose PostgreSQL only through the internal ClusterIP Service `hindsight-db:5432`. Other cluster workloads can attempt connections. Require SCRAM-SHA-256 password authentication for network logins. Bootstrap vector and required extensions before migrations, then use a restricted database owner for the API. Keep bootstrap administration local to the DB pod.
- Follow Karakeep’s six-hour ESO pattern in selfhosted with Homelab via `onepassword-store`. Map `openai_api_key/value` and `hindsight_api_token/value` to `HINDSIGHT_API_LLM_API_KEY` and `HINDSIGHT_API_TENANT_API_KEY` in top-level `existingSecret: hindsight-credentials`. This suppresses the chart Secret. Map `hindsight_db_password/value` separately to `hindsight-db-credentials/password` for role initialization and `postgresql.external.existingSecret` plus `existingSecretPasswordKey`. Use high-entropy URL-unreserved characters because the helper interpolates raw `$(POSTGRES_PASSWORD)`. Never supply literal URLs with credentials.
- Use the existing private HTTPS listener at `hindsight.edgard.org` targeting `hindsight-api:8888`. Replace the allowlist with one rule containing only `backendRefs`. All paths and methods reach the API, including bank administration. The native tenant extension checks the bearer for protected operations over HTTPS and direct Service access. Docs, schema, metrics and health remain reachable without a token. Require explicit Secret key references, reject missing or blank inputs before process start and gate startup on bank listing failing with missing or invalid tokens and succeeding with a valid token.
- Add a standalone Service selecting the API with port `http`, instance `hindsight`, uptime opt-in and HTTPS probe URL. Include raw Service metadata in Grafana inventory generation. Allow ordinary unauthenticated private GET of exact `/health` for Blackbox. Require a non-sensitive response. Use a cold startup budget, `/health/live` for liveness and `/health` for readiness. Check worker completion separately.
- Keep CPU-local `BAAI/bge-m3` (1024 dimensions), local reranking and bounded disposable cache. Verify cold starts and rebuild cache on restore. Changing embedding space requires reindexing.

### Approved OpenAI API settings

Reuse the existing API key. Exclude Codex authentication and routing. Replace shared-only Luna in `api.env` with these effective settings.

| Scope | Provider | Model | Reasoning effort | Max concurrent |
| --- | --- | --- | --- | --- |
| Default / global | `openai` | `gpt-6-luna` | low | 4 |
| Retain | `openai` | `gpt-6-luna` | low | 1 |
| Consolidation | `openai` | `gpt-6.2-sol` | medium | 1 |
| Reflect | `openai-responses` | `gpt-6.3-astra` | medium | 2 |

Retain inherits the default model and effort. Mental model refresh inherits the Reflect model and effort. Request English output. Set a 300-second LLM request timeout and a 600-second Reflect wall-clock budget. Concurrency limits are ceilings, not reservations. Serial Retain calls may slow bulk imports. Report extraction errors and disable new LLM traces; this does not remove existing traces.

## Risks / Trade-offs

- The bearer grants tenant-wide access across banks. Private clients can inspect API metadata without it. Check newly exposed endpoints on upgrades and block rollout on sensitive disclosure or failed authentication.
- Medium effort and higher global concurrency can increase spend and pressure Karakeep’s shared quota. Test compatibility with synthetic inputs in isolation. This does not establish a quality or cost improvement. Confirm model access, privacy and budget before merge. Keep private memories, prompts, responses, raw logs, tokens and connection strings out of evidence and Git. Check Karakeep after shared-key rotation.
- ESO refresh leaves running clients or stored DB roles stale → drain writes, coordinate role password change with ESO, restart DB for its login probe and recreate API, verify fresh delivery and reject old tokens. Restore matching prior role and provider fields on failure.
- Single node or bad migration → retain the PVC across rollback, expect downtime and bound loss by the last verified recovery point.

## Migration Plan

Combine both CPU request increases with the model changes to avoid a second API replacement. Check scheduling headroom for 1.75 additional CPUs. Record API, PostgreSQL and PVC identities before sync. Expect downtime for Recreate replacement of both pods, including the embedded worker. Preserve startup authentication, ingress, database contents, PVC and queue. Let pending work resume without replay, backfill, reconsolidation or reindexing.

On scheduling, readiness, authentication, processing or cost regression, revert the combined change by PR to the previous CPU requests, shared `gpt-6-luna`, global concurrency 2 and prior defaults. Repeat read-only checks from task 5.7. No database restore is needed for this configuration change.

### Deployment and recovery

1. Complete operator prerequisites in tasks 1.1–1.2 before merge. Start empty only on first installation. Require Secrets and DB login for successful startup and sync the route after the API passes startup and readiness.
2. Before upgrades record pins, schema, model and completed Velero backup. Rehearse restore with writers fenced and matching versions. Verify vector indexes and synthetic recall before release.
3. For routing regressions revert the HTTPRoute by PR to the previous allowlist and recheck health, protected Hermes access and blocked bank administration. Withdraw the route if access is unsafe.
4. On deployment failure close routing and stop writers through GitOps. Revert compatible pins by PR while preserving claims. For incompatible changes restore the pre-change backup separately, reconcile credentials, verify recall and obtain operator acceptance of any lost interval before switching bindings. Preserve failed data for investigation.
