# Hindsight

## Purpose

Give Hermes private personal memory that survives workload replacement and can be recovered independently of the workstation.

## ADDED Requirements

### Requirement: Private access

One catch-all rule on private HTTPS host `hindsight.edgard.org` SHALL forward every path and method to `hindsight-api:8888` without gateway bank filtering. The API SHALL require its native tenant bearer token for protected operations regardless of source IP. Docs, schema, metrics and health SHALL remain accessible without a token. The control-plane UI SHALL remain undeployed and public access SHALL remain unavailable.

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

Hindsight SHALL retain, semantically recall and reflect on a dedicated personal bank using CPU-local BGE-M3 embeddings and a shared OpenAI `gpt-6-luna` baseline for retention, consolidation and reflection.

#### Scenario: Model cutover

- **WHEN** the API restarts with the new baseline
- **THEN** all three operations inherit Luna, queued work resumes against the existing database and completed memories remain available without reprocessing

#### Scenario: Consolidation evaluation

- **WHEN** Sol is evaluated against Luna
- **THEN** the comparison uses only synthetic consolidation cases in isolation and leaves production on Luna unless a permanent override is separately justified and approved

#### Scenario: Persistent memory

- **WHEN** authenticated Hermes retains a unique fact, processing completes and both API and database restart
- **THEN** paraphrased recall finds the fact and reflection answers from it without an import or profile change

#### Scenario: Processing failure

- **WHEN** the database, model or provider prevents completion
- **THEN** the operation reports failure or visible pending work without false success, remote embedding fallback or loss of committed facts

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

#### Scenario: Unsafe downgrade

- **WHEN** the prior release cannot read the migrated schema or vector format
- **THEN** writers stay stopped until a compatible recovery point passes verification
