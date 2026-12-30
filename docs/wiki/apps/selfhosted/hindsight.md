# Hindsight

Purpose: retain, recall and reflect on personal memory in the Hermes bank independently of the workstation.
Status: current. Reviewed against: `beba907a` and this revision.

## Before rollout

Merge triggers automatic reconciliation. Confirm private DNS and TLS from
Hermes and the cluster, image and model download access, node headroom for
both workloads and disposable cache, and space for data, WAL and a restore.
Rehearse the pinned images with disposable data first. Verify non-root
initialization, migrations, restricted role login and CPU model loading within
the startup budget. Block release on failure.

Approve disclosure and cost before use. Embeddings and reranking stay local.
OpenAI processes memory text for retention, consolidation and reflection.
The [API values](../../../../apps/selfhosted/hindsight/values.yaml) request
English output and disable LLM tracing. Retain inherits Luna at low effort
to limit extraction costs. Consolidation uses Sol and Reflect uses Astra
via the Responses API, both at medium effort. Higher effort and concurrency
can increase spending and consume more of Karakeep's shared quota.
Follow [credential maintenance](../../operations/secrets-maintenance.md#hindsight)
and keep prompts, responses, connection strings and tokens out of diagnostics.

## Access and verification

The [route](../../../../apps/selfhosted/hindsight/manifests/hindsight.httproute.yaml)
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

## Worker identity

The [API values](../../../../apps/selfhosted/hindsight/values.yaml) give the
embedded worker a stable ID so it can recover interrupted work after pod
replacement. Keep a single replica with `Recreate`: concurrent workers must
not share an ID. Before changing the ID, let consolidation finish and verify
the old worker has no operations in progress. The new ID does not claim work
owned by the previous pod hostname.

## Model and CPU rollout

Before merge, verify model access and effective settings in isolation.
Use synthetic inputs for extraction, consolidation and Reflect tool calls.
Check the shared quota and budget, including mental model refreshes that
inherit the Reflect model. Record only aggregate results.

Combine the model change and higher CPU requests in one maintenance window.
Check scheduling headroom for the [API](../../../../apps/selfhosted/hindsight/values.yaml)
and [PostgreSQL](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.deployment.yaml).
Both use `Recreate`. Expect downtime while the database and API pods are
replaced. The embedded worker stops with the API. Pending work should resume
against the existing database.
Completed memories need no backfill, reconsolidation or reindexing.

Before sync, record the API pod, PostgreSQL pod and PVC UIDs. After sync,
use read-only checks to confirm Argo CD reports `Synced` and `Healthy`,
both replacement pods are ready and the original PVC is still bound.
Repeat the [authentication checks](#access-and-verification)
and follow existing queued work through operation status.
If the queue is empty, leave processing unverified. Do not submit or replay work.

If scheduling, readiness, authentication, processing or cost regresses,
revert the combined change by PR. Restore the previous CPU requests and
shared Luna settings. Repeat the read-only checks. No database restore is
needed.

## Diagnosis and rollback

The [uptime Service](../../../../apps/selfhosted/hindsight/manifests/hindsight-uptime.service.yaml)
probes private HTTPS health without credentials. Verify the response contains
no sensitive information. For missing samples check Service discovery and
Blackbox. For failures check Gateway endpoints, startup authentication, ESO,
database readiness, model downloads, cache space and memory pressure.
Healthy HTTP alone cannot prove embedded worker completion. Check operation
state and provider quota separately. A failed Retain does not guarantee that
no facts were saved. Check operation status before retrying. Serial Retain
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
through GitOps. Preserve the claim. Revert compatible versions through a PR.
For incompatible migrations use the [fenced restore](../../operations/velero-recovery.md#recover-hindsight).

## Sources

- [Chart pin](../../../../apps/selfhosted/hindsight/app.yaml) and [API values](../../../../apps/selfhosted/hindsight/values.yaml)
- [Database bootstrap](../../../../apps/selfhosted/hindsight/manifests/hindsight-db-init.configmap.yaml) and [claim](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.persistentvolumeclaim.yaml)

## Related pages

- [Hermes](../workstations/hermes.md)
- [Monitoring](../../architecture/uptime.md)
- [Networking](../../architecture/networking.md)
