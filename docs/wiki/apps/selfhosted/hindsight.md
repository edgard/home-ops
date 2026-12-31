# Hindsight

Purpose: retain, recall and reflect on personal memory in the Hermes bank independently of the workstation.
Status: current. Reviewed against: `83a831b4` and this revision.

**Retirement hold.** The API and embedded worker are scaled to zero.
The route and uptime target are withdrawn. Keep PostgreSQL available
for the last aggregate queue and ownership check.

PostgreSQL is stopped. Keep both retained volumes offline.

## Before rollout

Merge triggers automatic reconciliation. Confirm private DNS and TLS from
Hermes and the cluster, image and model download access, node headroom for
both workloads and disposable cache, and space for data, WAL and a restore.
Rehearse the pinned images with disposable data first. Verify non-root
initialization, migrations, restricted role login and CPU model loading within
the startup budget. Block release on failure.

Approve disclosure and plan capacity before use. Embeddings and reranking stay
local. Native `chatgpt` processes memory text for all LLM stages under an
independent grant. The [API values](../../../../apps/selfhosted/hindsight/values.yaml)
request English output, report extraction failures and disable new LLM traces.
Retain inherits Luna at low effort. Consolidation uses Sol and Reflect uses
Astra at medium effort. Mental model refresh inherits Reflect settings.
Plan limits can still delay work. Check effective settings and synthetic
extraction, consolidation and Reflect tool calls in isolation.

## Access and verification

The [route](../../../../apps/selfhosted/hindsight/stages/hindsight.httproute.yaml)
forwards every path and method on private HTTPS host `hindsight.edgard.org`
to `hindsight-api:8888`, including bank administration. The API enforces
tenant bearer authentication for protected operations over HTTPS and direct
Service access. Anyone with the token and network access can administer all
banks in the tenant. The control-plane UI remains disabled.

The [PostgreSQL Service](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.service.yaml)
uses the default internal ClusterIP. Other cluster workloads can attempt
connections. Verify that PostgreSQL has no external endpoint, the API can
log in and network logins with missing or invalid passwords fail.

Check fresh ESO delivery, Argo health and the route's `Accepted` and
`ResolvedRefs` conditions. The startup probe checks bank listing on loopback.
Repeat `GET /v1/default/banks` from Hermes over HTTPS and from inside the
cluster through the API Service. Expect a successful listing with a valid
transient bearer and rejection with missing or invalid tokens. Keep live
checks read-only and omit bank contents from diagnostics.

Without a token, verify private access to API docs, OpenAPI schema, metrics
and `/health`. Check for memory or credential disclosure and review newly
reachable endpoints on upgrades. Confirm public access remains unavailable.
Block rollout on authentication failure or sensitive disclosure.

In isolation with disposable data, check that unauthorized memory reads and
writes fail over HTTPS and direct Service access. Leave profiles unchanged.
Retain a unique synthetic fact, follow the returned operation to completion,
restart both workloads and paraphrase the question for recall and reflection.
Confirm the expected answer and the stored vector width against the configured
model. Repeat after upgrades. Changing embedding space requires reindexing.

## LLM concurrency

The [API values](../../../../apps/selfhosted/hindsight/values.yaml) cap all
stages at five simultaneous LLM calls combined. Consolidation can use up to
four, Retain one and Reflect two. Stage limits reserve no slots. With four
consolidation calls running, Retain and Reflect share one remaining slot.

For rollout or rollback, park all submitters before merge. Use read-only
[database checks](#database-checks) across all banks to confirm no pending,
processing or claimed work through outgoing worker exit. Hold on uncertainty
or new work. Expect brief downtime for the single Recreate API. Verify Argo
sync and health, API readiness, effective limits and unchanged DB pod and PVC
bindings before resuming submissions. Monitor queue progress and throttling.
If performance regresses, restore only the global and consolidation limits
to four and one by PR under the same idle conditions.

## Provider handoff

1. Verify the database backup. Stage the protected grant claim separately
   before API sync and complete [exclusive enrolment](../../operations/secrets-maintenance.md#hindsight).
   Park all submitters, including direct clients, through acceptance.
2. Immediately before authorizing merge and continuously until the outgoing
   pod exits, use the [database checks](#database-checks) below. Require
   only the original released PENDING quota retry, with both worker ID and
   claim time NULL. Allow historical consolidation backlog. Require ample time
   before `next_retry_at` for sync, shutdown, cold start, checks and contingency.
   Hold on any change or uncertainty. The embedded worker still uses the pod
   hostname, so replacement during a claim risks stranding work.
3. Expect downtime for the single Recreate API. Verify fresh tenant-only ESO
   delivery, no inherited metered key, Argo Synced and Healthy, one ready API,
   persistent private grant, unchanged DB pod and both original bindings.
   Confirm effective settings and repeat [access checks](#access-and-verification).
   Watch the original retry resume when due and consolidation advance through
   aggregate status and backlog trends before releasing clients. If progress
   cannot be verified, keep clients parked. Publish only pass/fail.

### Database checks

Use the local socket in the [DB deployment](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.deployment.yaml)
even when no API is Ready.

```sh
kubectl -n selfhosted exec -it deploy/hindsight-db -- env PGOPTIONS='-c default_transaction_read_only=on' psql -X -w -U hindsight -d hindsight
```

Use fresh read-only snapshots across all banks. Aggregate outstanding operations
by status, retry reason and ownership, checking the earliest due time against
the database clock. Require no processing, claimed or additional work before
replacement. Keep identifiers, contents, raw errors and results private.

### Failed replacement

Fence routing and all writers. Apply the same safe window before stopping a
healthy worker. Hold API replicas at zero through approved GitOps. Check the
controller and actual pod termination independently of readiness, exclude any
other grant consumer and use DB aggregates to prove no processing or claims.
Hold and escalate on stranded work or doubt. Preserve both PVCs and all queue
state. Never edit the live DB, release claims manually, replay, backfill,
reconsolidate or reindex for this switch.

Prefer forward repair or exclusive re-enrolment. Only with separate billing
approval and verified funded quota, restore Hindsight's prior
`openai_api_key/value` mapping to `HINDSIGHT_API_LLM_API_KEY` by PR while
stopped. Verify fresh ESO delivery of both keys without displaying values
before restoring global `openai`, Reflect `openai-responses`, explicit key
reference and prior startup checks by PR. Keep the grant PVC protected.
Recheck the safe window before restart and repeat acceptance on either path.
Provider recovery needs no database restore.

## Database capacity

Size the [DB claim](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.persistentvolumeclaim.yaml)
for PostgreSQL data, WAL and blocks retained by hourly snapshots.
[Expand in place](../../architecture/storage.md#appdata-expansion) and leave
the grant claim and workloads unchanged. Verify authenticated recall and
aggregate queue progress without writing or replaying work. If recovery is
uncertain, hold further changes and keep the larger request and recovery points.

## Diagnosis and rollback

The [uptime Service](../../../../apps/selfhosted/hindsight/stages/hindsight-uptime.service.yaml)
probes private HTTPS health without credentials. Verify the response contains
no sensitive information. For missing samples check Service discovery and
Blackbox. For failures check Gateway endpoints, startup authentication, ESO,
database readiness, model downloads, cache space and memory pressure.
Healthy HTTP alone cannot prove embedded worker completion. Check operation
state and provider quota separately. A failed Retain does not guarantee that
no facts were saved. Inspect aggregate status without replay. Serial Retain
calls can slow imports even with a higher global limit. Distinguish a single
call timeout from Reflect exhausting its wall-clock budget across calls.
In isolation interrupt each dependency and confirm pending or failed work
is visible and committed facts survive.

For a routing regression, restore the previous HTTPRoute allowlist by PR.
Recheck `/health`, authenticated access to an existing Hermes operation and
rejection of bank listing at the gateway. Withdraw the route if access is unsafe.

The [database](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.deployment.yaml)
stores data and WAL together. The API rebuilds its cache on pod replacement.
Before upgrades record the schema, image pins, model, marker and verified
backup. For deployment rollback withdraw the route and stop the API including its worker
through GitOps. Preserve both claims. Revert compatible versions through a PR.
For incompatible migrations use the [fenced restore](../../operations/velero-recovery.md#recover-hindsight).

## Sources

- [Chart pin](../../../../apps/selfhosted/hindsight/app.yaml) and [API values](../../../../apps/selfhosted/hindsight/values.yaml)
- [Database bootstrap](../../../../apps/selfhosted/hindsight/manifests/hindsight-db-init.configmap.yaml) and [claim](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.persistentvolumeclaim.yaml)

## Related pages

- [Monitoring](../../architecture/uptime.md)
- [Networking](../../architecture/networking.md)
