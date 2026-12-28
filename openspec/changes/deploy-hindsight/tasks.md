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
- [x] 3.3 Add uptime Service and exact health rule. Run `task generate` and `task generate:check`, verify one Application and probe identity, simulate failure and missing-sample alerts. Review `docs/wiki/architecture/uptime.md` and `networking.md`.
- [x] 3.4 Write `docs/wiki/apps/selfhosted/hindsight.md` covering prerequisites, provider costs, failure diagnosis and rollback. Link from index, update sources and log, check December review and run `task test -- validation/test_wiki.py`.
- [ ] 3.5 Verify actual 1.4.1 startup, tenant extension, bank paths, negative authentication including direct API access, health response, OpenAI, CPU BGE-M3 dimensions and cold-start budget with synthetic inputs in isolation.

## 4. Integration and production acceptance

- [x] 4.1 Run `task fmt`, focused offline tests and strict OpenSpec validation. Review local changes and ignored files and clean scratch space.
- [x] 4.2 Operator reported 78 passed in `task check` and recorded the wiki review in the branch PR.
- [ ] 4.3 Verify fresh ESO keys, Argo health and ClusterIP-only PostgreSQL exposure. Verify database login succeeds with valid credentials and fails with missing or invalid credentials. From Hermes use transient credentials and synthetic data to prove retain, worker completion, recall and reflect across restarts. Confirm absent and invalid tokens, excluded routes and public access fail.
- [ ] 4.4 Exercise dependency loss, rotation and rollback in isolation. Confirm sanitized failures, alert activation and clearance, restored writes and rejection of superseded tokens.
- [ ] 4.5 Verify completed DataUpload and isolated restore with matching pins, DB integrity and marker recall. Record recovery point and elapsed downtime before declaring production ready.
