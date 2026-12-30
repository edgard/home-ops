# Design

## Context

The single-node ApplicationSet auto-syncs and prunes on merge. Chart 1.4.1 defaults include a UI and a floating pgvector image with literal credentials. Its API Service lacks uptime metadata hooks.

## Goals / Non-Goals

Run one production bank (`hermes`) with bounded downtime and independently restorable data. Exclude HA, profile edits, client enrollment, history import and workstation credential changes.

## Decisions

- Use `oci://images.hindsight.ai/charts/hindsight` version `1.4.1`, path `.`, release `hindsight`. Use one Recreate API with embedded worker to avoid duplicate CPU model loads. Disable dedicated workers, controlPlane, postgresql, ingress, gatewayApi and TEI.
- Run a separate single-writer Recreate PostgreSQL workload using a verified digest of `pgvector/pgvector` for PG16, readiness and one standalone RWO `zfs-appdata` PVC for data and WAL. Expose PostgreSQL only through the internal ClusterIP Service `hindsight-db:5432`. Other cluster workloads can attempt connections. Require SCRAM-SHA-256 password authentication for network logins. Bootstrap vector and required extensions before migrations, then use a restricted database owner for the API. Keep bootstrap administration local to the DB pod.
- Keep six-hour ESO delivery via `onepassword-store`. Set the Hindsight API ExternalSecret to sync wave `-1`. Retain top-level `existingSecret: hindsight-credentials`, the `hindsight_api_token/value` mapping to `HINDSIGHT_API_TENANT_API_KEY` and its required explicit reference. Remove only Hindsight’s `HINDSIGHT_API_LLM_API_KEY` mapping and `extraEnv` reference. Leave the shared source and Karakeep untouched. Keep the separate URL-safe DB password in `hindsight-db-credentials/password`.
- Use the existing private HTTPS listener and hostname targeting `hindsight-api:8888`. Preserve one rule containing only `backendRefs`. All paths and methods reach the API, including bank administration. The native tenant extension checks the bearer for protected operations over HTTPS and direct Service access. Docs, schema, metrics and health remain reachable without a token. Require explicit Secret key references, reject missing or blank inputs before process start and gate startup on bank listing failing with missing or invalid tokens and succeeding with a valid token.
- Add a standalone Service selecting the API with port `http`, instance `hindsight`, uptime opt-in and HTTPS probe URL. Include raw Service metadata in Grafana inventory generation. Allow ordinary unauthenticated private GET of exact `/health` for Blackbox. Require a non-sensitive response. Use a cold startup budget, `/health/live` for liveness and `/health` for readiness. Check worker completion separately.
- Keep CPU-local `BAAI/bge-m3` (1024 dimensions), local reranking and bounded disposable cache. Verify cold starts and rebuild cache on restore. Changing embedding space requires reindexing.

### Native provider

Set global `HINDSIGHT_API_LLM_PROVIDER=chatgpt` and remove `HINDSIGHT_API_REFLECT_LLM_PROVIDER` so all stages inherit it. Preserve the effective settings below.

| Scope | Provider | Model | Reasoning effort | Max concurrent |
| --- | --- | --- | --- | --- |
| Default / global | `chatgpt` | `gpt-6-luna` | low | 4 |
| Retain | `chatgpt` | `gpt-6-luna` | low | 1 |
| Consolidation | `chatgpt` | `gpt-6.2-sol` | medium | 1 |
| Reflect | `chatgpt` | `gpt-6.3-astra` | medium | 2 |

Retain inherits the default model and effort. Mental model refresh inherits the Reflect model and effort. Request English output. Set a 300-second LLM request timeout and a 600-second Reflect wall-clock budget. Concurrency limits are ceilings, not reservations. Serial Retain calls may slow bulk imports. Report extraction errors and disable new LLM traces; this does not remove existing traces.

### Grant lifecycle

Stage a standalone 1Gi `zfs-appdata` RWO PVC `hindsight-chatgpt` before changing the API. Set `app.kubernetes.io/instance: hindsight-chatgpt` to keep the DB restore selector unique and Argo sync options `Prune=false,Delete=false`. Mount the claim at `/home/hindsight/.hindsight` with a private writable `chatgpt` subdirectory with `fsGroup: 1000` and `fsGroupChangePolicy: OnRootMismatch`. Use a private runtime-owned directory (0700) and grant (0600) inside the volume. Verify modes after remount. RWO alone cannot exclude another writer on the node.

Enrol directly on the claim with a pinned, isolated ephemeral job using native interactive sign-in under operator control. Never copy workstation, Hermes or Codex credentials. Remove the job and verify exclusive access before API startup. Repeat under the recovery fence for lost, revoked or unusable state.

On every start retain tenant extension, bearer and DB guards. Replace the metered key requirement with rejection on presence, even empty, since chart `envFrom` can carry stale data despite wave ordering. Before launching the service, use pinned native grant handling without login or fallback. Validate the local directory and regular file without following links, ownership, private modes, writability, complete token set, approved plan scope, client and host binding before refresh. Preserve native optional expiry and subject semantics. Require any returned expiry to be fresh and any subject to be nonblank. Preserve the client, host and any initial subject across refresh. Allow an expired access token only for renewal. Require a usable fresh grant and repeat checks after refresh. Reopen from disk and compare the entire saved grant with the native result including rotated refresh material, identity and expiry. Reject partial writes or in-memory-only success. Require successful verifier exit and a single exact success marker. Suppress provider diagnostics.

## Risks / Trade-offs

- Plan limits can still stall work. Synthetic provider calls establish compatibility only. Keep public evidence to aggregate pass/fail without plan or account details, host or operation identifiers, counts, timing, credentials, private content or raw logs.
- The tenant bearer grants cross-bank access. Block release on disclosure or failed authentication. Coordinate tenant or DB rotation separately with fresh ESO delivery, role alignment and client restarts.
- Backup copies contain sensitive renewable state. Restrict access, verify both uploads and retain the DB-only drill. Never activate a copied production grant in isolation.

## Migration Plan

1. Stage storage and enrolment separately so auto-sync cannot replace the API before the grant is ready. Verify the pinned render, guard and non-secret settings first. Leave PostgreSQL, CPU, ingress and the hostname-based embedded worker unchanged. Defer stable ID independently until consolidation completes.
2. Park all submitters. Immediately before authorizing auto-sync and continuously through outgoing worker shutdown, check read-only aggregate state. Require only the original released PENDING quota retry with NULL worker ID and NULL claim time, no processing, claims or other work, and ample margin before `next_retry_at` for sync, shutdown, cold startup, checks and contingency. Historical consolidation backlog may remain. Hold on any change or uncertainty. A replacement hostname could strand a claim.
3. Confirm fresh tenant-only ESO delivery, exclusive mount, one ready API, unchanged DB pod and bindings, effective settings and authentication per task 4.6. Observe the original retry resume when due and consolidation advance via aggregate status and backlog trends before releasing submissions. Health alone is insufficient. Never mutate the DB or queue, clear claims, replay, backfill, reconsolidate or reindex.

### Failed handoff

Keep submissions parked and fence all writers including direct clients. If an outgoing API is healthy, reapply the safe window before stopping it. If no API is ready, do not depend on its status endpoint or infer worker exit from readiness. Use approved GitOps to hold API replicas at zero as needed. Check controller state and pod termination independently of the API to prove no worker or grant writer remains. Use the local socket in `deploy/hindsight-db` for read-only aggregates showing no processing or claimed operations. Preserve every PVC and operation claim. Hold and escalate on ambiguity or stranded work.

Prefer forward repair or exclusive re-enrolment. Only with explicit renewed billing approval and verified working quota, restore the prior Hindsight `openai_api_key/value` → `HINDSIGHT_API_LLM_API_KEY` mapping through ESO while the API stays stopped. Verify fresh delivery of both expected keys without disclosure **before** returning global `openai`, Reflect `openai-responses`, key reference and startup checks by PR. Keep the OAuth claim protected. Recheck queue safety before restart and repeat acceptance before reopening. Neither path requires database restoration.

### First installation and version upgrades

1. Complete operator prerequisites in tasks 1.1–1.2 and enrolment before merge. Start empty only on first installation. Require Secrets and DB login for successful startup and sync the route after the API passes startup and readiness.
2. Before upgrades record pins, schema, model and completed Velero backup. Rehearse restore with writers fenced and matching versions. Verify vector indexes and synthetic recall before release.
3. For routing regressions revert the HTTPRoute by PR to the previous allowlist and recheck health, protected Hermes access and blocked bank administration. Withdraw the route if access is unsafe.
4. On deployment failure close routing and stop writers through GitOps. Revert compatible pins by PR while preserving claims. For incompatible changes restore the pre-change backup separately, reconcile credentials, verify recall and obtain operator acceptance of any lost interval before switching bindings. Preserve failed data for investigation.
