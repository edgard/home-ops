# hindsight Specification

## Purpose

Give Hermes private personal memory that survives workload replacement and can be recovered independently of the workstation.

## Requirements

### Requirement: Private access

One catch-all rule on the existing private HTTPS hostname SHALL forward every path and method to `hindsight-api:8888` without gateway bank filtering. The API SHALL require its native tenant bearer token for protected operations regardless of source IP. Docs, schema, metrics and health SHALL remain accessible without a token. The control-plane UI SHALL remain undeployed and public access SHALL remain unavailable.

#### Scenario: Private token holder

- **WHEN** a private client presents the valid Hermes token
- **THEN** it can retain, recall, reflect and check operation status for the Hermes bank through the shared HTTPS gateway

#### Scenario: Authenticated bank listing

- **WHEN** a private client requests `GET /v1/default/banks` over HTTPS with the valid tenant bearer
- **THEN** the API lists the tenant’s banks without changing bank data

#### Scenario: Unauthorized caller

- **WHEN** a caller attempts memory operations or bank administration with a missing or invalid bearer over HTTPS or directly through the API Service
- **THEN** the API denies access without exposing or changing bank data

#### Scenario: Token-free private endpoints

- **WHEN** a private client requests API docs, OpenAPI schema, metrics or health without a token
- **THEN** the API serves each endpoint without disclosing memory or credentials

#### Scenario: Credential failure

- **WHEN** credentials are missing, empty or stale at release
- **THEN** release verification fails without disclosing values or enabling anonymous protected operations

### Requirement: Database access

PostgreSQL SHALL be exposed only through an internal ClusterIP Service and SHALL require valid database credentials for network connections.

#### Scenario: Database authentication

- **WHEN** a client connects through the internal PostgreSQL Service with missing or invalid database credentials
- **THEN** PostgreSQL rejects the login

### Requirement: Personal memory

Hindsight SHALL retain, semantically recall and reflect on a dedicated personal bank using CPU-local BGE-M3 embeddings and local reranking. It SHALL use Hindsight 1.4.1 native `chatgpt` for every LLM stage, produce English output and keep new LLM tracing disabled.

#### Scenario: Stage selection

- **WHEN** synthetic facts are retained, consolidated and queried through Reflect
- **THEN** the default and Retain use `gpt-6-luna` at low reasoning effort
- **AND** consolidation uses `gpt-6.2-sol` at medium effort and Reflect uses `gpt-6.3-astra` at medium effort
- **AND** generated output is in English and no new LLM traces are emitted

#### Scenario: Concurrent operations

- **WHEN** simultaneous demand exceeds capacity
- **THEN** at most 4 LLM calls run globally, with at most 1 for Retain, 1 for consolidation and 2 for Reflect

#### Scenario: Time limits

- **WHEN** a provider stalls or Reflect makes multiple calls
- **THEN** the configured LLM request timeout is 300 seconds and Reflect has a 600-second wall-clock budget across calls

#### Scenario: Extraction error

- **WHEN** fact extraction fails during Retain
- **THEN** the operation reports failure instead of silently accepting incomplete extraction

#### Scenario: Persistent memory

- **WHEN** authenticated Hermes retains a unique fact, processing completes and both API and database restart
- **THEN** paraphrased recall finds the fact and reflection answers from it without an import or profile change

#### Scenario: Processing failure

- **WHEN** the database, model or provider prevents completion
- **THEN** the operation reports failure or visible pending work without false success, remote embedding fallback or loss of committed facts

### Requirement: Independent provider authentication

Hindsight SHALL use only its own independently enrolled OAuth grant for plan access. Startup SHALL fail closed before the API or embedded worker starts, without interactive login, credential sharing or metered fallback.

#### Scenario: Exclusive grant storage

- **WHEN** the API is replaced
- **THEN** its protected writable grant survives on a separate private claim with no concurrent enrolment writer
- **AND** missing or invalid state blocks processing until repaired or independently re-enrolled

#### Scenario: Fresh delivery

- **WHEN** Hindsight starts with fresh ESO delivery
- **THEN** `hindsight-credentials` supplies only the unchanged `HINDSIGHT_API_TENANT_API_KEY` and database authentication remains separate
- **AND** even an empty `HINDSIGHT_API_LLM_API_KEY` inherited via stale `envFrom` blocks startup

#### Scenario: Grant validation and renewal

- **WHEN** the local grant is checked before and after native refresh
- **THEN** startup requires a private regular file owned by the runtime user, complete credentials, approved plan scope and matching provider host and client
- **AND** expiry and subject are optional, but a returned expiry must be fresh, a supplied subject must be nonblank and any initial subject must match after refresh
- **AND** startup requires successful verifier exit and only the expected success marker
- **AND** an unsafe path, invalid grant, failed refresh or incomplete persistence of the refreshed grant on disk blocks startup without revealing details

### Requirement: Provider-only handoff

The service SHALL retain one Recreate API with its hostname-based embedded worker and preserve the original operation and all storage. Operators SHALL park submissions throughout replacement and verify progress with read-only aggregate checks.

#### Scenario: Safe retry window

- **WHEN** the sole outstanding work is a released PENDING quota retry with NULL worker ID and NULL claim time with ample time before `next_retry_at` for replacement and verification
- **THEN** replacement may proceed with historical backlog intact, API and PostgreSQL CPU requests of 2 and 1 and limits of 4 and 2 respectively
- **AND** PostgreSQL and its binding stay unchanged, startup authentication passes and the same retry resumes when due with observable consolidation progress

#### Scenario: Window lost

- **WHEN** status or ownership changes during handoff before the outgoing worker exits, any work is processing or claimed, other work appears, time is insufficient or evidence is uncertain
- **THEN** hold replacement and reassess without database changes, operation edits, replay or backfill

#### Scenario: No ready API during recovery

- **WHEN** the replacement fails and no outgoing API is ready
- **THEN** fence writers and require proof of worker exit from controller and pod state and read-only DB deployment aggregates showing no processing or claims before re-enrolment or rollback
- **AND** preserve both claims and block metered return without explicit billing approval, working quota and verified fresh restoration of the approved ESO mapping

### Requirement: Operational visibility

Operators SHALL detect unavailable service and missing monitoring independently of GitOps sync without exposing memory or credentials.

#### Scenario: Internal uptime

- **WHEN** Blackbox probes the private HTTPS health path without credentials
- **THEN** readiness is observable without disclosing memory or granting access to bank operations

#### Scenario: Silent outage

- **WHEN** readiness fails repeatedly or probe samples disappear beyond the alert window
- **THEN** Grafana identifies Hindsight and clears the alert after sustained recovery

### Requirement: Recoverable state

Operators SHALL be able to recover the personal bank from a verified backup and safely reverse an incompatible upgrade.

#### Scenario: Restore verification

- **WHEN** an isolated restore uses a compatible database, model and API
- **THEN** authenticated recall finds a pre-backup marker with production storage untouched

#### Scenario: Separate credential recovery

- **WHEN** the database-only recovery selector is applied
- **THEN** it selects only `hindsight-db` and excludes the separately backed-up `hindsight-chatgpt` claim
- **AND** a missing or stale grant requires independent re-enrolment before provider use without restoring database state to repair access

#### Scenario: Unsafe downgrade

- **WHEN** the prior release cannot read the migrated schema or vector format
- **THEN** writers stay stopped until a compatible recovery point passes verification
