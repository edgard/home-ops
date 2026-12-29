# Tasks

## 1. Operator prerequisites before merge

- [ ] 1.1 Confirm OpenAI model access, privacy and quota approval, model download access, CPU/RAM/disk headroom and private DNS/TLS. Record sanitized evidence or block rollout.
- [x] 1.2 Verify existing `openai_api_key/value` and provision independent `hindsight_api_token/value` and URL-safe `hindsight_db_password/value` in Homelab. Scoped read-only ESO preflight passed without value output.

## 2. Storage and credentials

- [x] 2.1 Add both ExternalSecrets and document ownership and rotation in `docs/wiki/operations/secrets-maintenance.md`. Check rendered consumers and negative tests for missing mappings.
- [x] 2.2 Pin PG16 pgvector, add the non-root DB workload, role bootstrap, internal ClusterIP Service with PostgreSQL password authentication and explicit claim.
- [x] 2.3 Verify one claim in focused cold recovery discovery and coverage by both schedule sources. Document fenced restore, credential alignment and downgrade checks in `docs/wiki/operations/velero-recovery.md`.
- [ ] 2.4 Verify non-root startup, extension creation, restricted role login, migrations and restart against disposable data.

## 3. Service and visibility

- [x] 3.1 Add chart metadata, values and manifests under `apps/selfhosted/hindsight`. Inspect the local 1.4.1 render for pins, one embedded worker configuration, Secret references, CPU/cache bounds, probes and absence of bundled DB, UI, chart Secrets and unintended routes.
- [x] 3.2 Configure native tenant authentication and private bank routes. Exercise startup guards with synthetic credentials and simulated authentication responses.
- [x] 3.3 Add uptime Service and configure the `/health` probe. Run `task generate` and `task generate:check`, verify one Application and probe identity, simulate failure and missing-sample alerts. Review `docs/wiki/architecture/uptime.md` and `networking.md`.
- [x] 3.4 Write `docs/wiki/apps/selfhosted/hindsight.md` covering prerequisites, provider costs, failure diagnosis and rollback. Link from index, update sources and log, check December review and run `task test -- validation/test_wiki.py`.
- [ ] 3.5 Verify actual 1.4.1 startup, tenant extension, bank paths, negative authentication including direct API access, health response, OpenAI, CPU BGE-M3 dimensions and cold-start budget with synthetic inputs in isolation.
- [x] 3.6 Remove `matches` from the single rule in `hindsight.httproute.yaml`, keeping only `backendRefs`.
- [x] 3.7 Update `docs/wiki/apps/selfhosted/hindsight.md` and `docs/wiki/log.md` for tenant-wide access, token-free endpoints, checks and rollback.
- [ ] 3.8 Inspect the render for the unchanged private listener, hostname and API backend, all paths and methods, no bank filters or UI, and no model or worker changes from routing. Record wiki review in the PR. Run `task test -- validation/test_wiki.py`, `openspec validate deploy-hindsight --strict`, `task fmt` and `task check` before commit.

## 4. Integration and production acceptance

- [x] 4.1 Run `task fmt`, focused offline tests and strict OpenSpec validation. Review local changes and ignored files and clean scratch space.
- [x] 4.2 Operator reported 78 passed in `task check` and recorded the wiki review in the branch PR.
- [ ] 4.3 Verify fresh ESO keys, Argo health and ClusterIP-only PostgreSQL exposure. Verify database login succeeds with valid credentials and fails with missing or invalid credentials. In isolation use transient credentials and synthetic data to prove retain, worker completion, recall and reflect across restarts. Confirm route acceptance and resolved references, token-free docs, schema, metrics and health, and no public access.
- [ ] 4.4 Exercise dependency loss, rotation and rollback in isolation. Confirm sanitized failures, alert activation and clearance, restored writes and rejection of superseded tokens.
- [ ] 4.5 Verify completed DataUpload and isolated restore with matching pins, DB integrity and marker recall. Record recovery point and elapsed downtime before declaring production ready.
- [ ] 4.6 Keep live checks read-only. Verify `GET /v1/default/banks` succeeds with a valid tenant bearer and fails with missing or invalid tokens over private HTTPS and direct Service access. Block release on failure or sensitive disclosure. In isolation verify unauthorized memory reads and writes fail on both paths and rehearse route rollback and rechecks.

## 5. OpenAI API stage configuration

Task 5.2 records the superseded shared baseline only. Earlier checks do not verify the stage settings.

- [ ] 5.1 Confirm privacy, shared quota and budget under 1.1 before rollout. Model access verified separately in 5.4.
- [x] 5.2 Change only `api.env.HINDSIGHT_API_LLM_MODEL` in `apps/selfhosted/hindsight/values.yaml`. Verify the rendered diff shows only `gpt-4o-mini` → `gpt-6-luna` with no operation overrides.
- [x] 5.3 Compare the pinned chart renders before and after the `api.env` change. Verify the only additional changes are the CPU requests in the API render and standalone PostgreSQL manifest. Limits are unchanged. Secret references, CPU BGE-M3 and startup checks are intact.
- [x] 5.4 Verify model access with synthetic Hindsight client calls in isolation. Luna extracted English facts, Sol processed a consolidation batch and Astra returned a Reflect tool call. No bank writes or end-to-end worker or Reflect test.
- [x] 5.5 Check the pinned image configuration offline. Confirm Retain inherits Luna/low, the 4/1/1/2 concurrency ceilings, 300s request and 600s Reflect budgets, extraction errors on and tracing off. Verify local providers, cache path, embedded worker, observations and auto-consolidation defaults.
- [x] 5.6 Update `docs/wiki/apps/selfhosted/hindsight.md` and `docs/wiki/log.md` in the implementation PR for stage selection, costs, failure diagnosis, combined downtime and rollback. Record Wiki review and run the checks in 3.8 before commit.
- [ ] 5.7 Recheck scheduling headroom and record API pod, DB pod and PVC UIDs before sync. After sync verify Argo Synced/Healthy, both replacement pods ready, unchanged bound PVC UID, authentication per 4.6 and existing queue progress via read-only status. If empty, leave processing unverified. Never submit or replay live work.
- [ ] 5.8 On regression revert both CPU requests and the stage settings by PR to shared Luna, global concurrency 2 and prior defaults. Repeat 5.7 without restoring storage.
