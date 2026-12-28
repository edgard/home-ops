# Hindsight

Purpose: retain, recall and reflect on personal memory in the Hermes bank independently of the workstation.
Status: current. Reviewed against: `f61a427b` and this revision.

## Before rollout

Merge triggers automatic reconciliation. Confirm private DNS and TLS from
Hermes and the cluster, image and model download access, node headroom for
both workloads and disposable cache, and space for data, WAL and a restore.
Rehearse the pinned images with disposable data first. Verify non-root
initialization, migrations, restricted role login, CPU model loading within
the startup budget and database policy enforcement. Block release on failure.

Approve disclosure and cost before use. Local embeddings and reranking still
leave OpenAI processing memory text for extraction and reflection. The shared
key consumes Karakeep's quota. Follow [credential maintenance](../../operations/secrets-maintenance.md#hindsight)
and keep prompts, responses, connection strings and tokens out of diagnostics.

## Access and verification

The [route](../../../../apps/selfhosted/hindsight/manifests/hindsight.httproute.yaml)
uses the private HTTPS listener. The bearer token identifies Hermes. Anyone
with it and network access can act as Hermes. The route limits memory operations
to the `hermes` bank. Treat the tenant key as service-wide inside the cluster.
The [database policy](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.networkpolicy.yaml)
selects API pods in the same namespace. Verify enforcement with a connection
from the API and a denied connection from an unrelated pod. A policy object
alone cannot establish that the CNI enforces it.

Check fresh ESO delivery, Argo health and accepted route references. The API
startup probe tests bank listing on loopback with missing, invalid and valid
credentials before Service readiness. From Hermes use a transient bearer token
and synthetic input. Check unauthorized reads and writes fail through HTTPS
and directly on the API Service. Verify public access, other banks, UI, docs
and metrics are unavailable through the route. Leave profiles unchanged.

Retain a unique synthetic fact, follow the returned operation to completion,
restart both workloads and paraphrase the question for recall and reflection.
Confirm the expected answer and the stored vector width against the configured
model. Repeat after upgrades. Changing embedding space requires reindexing.

## Diagnosis and rollback

The [uptime Service](../../../../apps/selfhosted/hindsight/manifests/hindsight-uptime.service.yaml)
probes private HTTPS health without credentials. Verify the response contains
no sensitive information. For missing samples check Service discovery and
Blackbox. For failures check Gateway endpoints, startup authentication, ESO,
database readiness, model downloads, cache space and memory pressure.
Healthy HTTP alone cannot prove embedded worker completion. Check operation
state and provider quota separately. In isolation interrupt each dependency
and confirm pending or failed work is visible and committed facts survive.

The [database](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.deployment.yaml)
stores data and WAL together. The API rebuilds its cache on pod replacement.
Before upgrades record the schema, image pins, model, marker and verified
backup. For rollback withdraw the route and stop the API including its worker
through GitOps. Preserve the claim. Revert compatible versions through a PR.
For incompatible migrations use the [fenced restore](../../operations/velero-recovery.md#recover-hindsight).

## Sources

- [Chart pin](../../../../apps/selfhosted/hindsight/app.yaml) and [API values](../../../../apps/selfhosted/hindsight/values.yaml)
- [Database bootstrap](../../../../apps/selfhosted/hindsight/manifests/hindsight-db-init.configmap.yaml) and [claim](../../../../apps/selfhosted/hindsight/manifests/hindsight-db.persistentvolumeclaim.yaml)

## Related pages

- [Hermes](../workstations/hermes.md)
- [Monitoring](../../architecture/uptime.md)
- [Networking](../../architecture/networking.md)
