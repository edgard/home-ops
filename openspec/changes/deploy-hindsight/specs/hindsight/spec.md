# Hindsight

## Purpose

Give Hermes private personal memory that survives workload replacement and can be recovered independently of the workstation.

## ADDED Requirements

### Requirement: Private access

The private HTTPS route SHALL expose memory operations only for the Hermes bank. The API SHALL identify the client by the Hermes bearer token, independent of source IP. PostgreSQL SHALL be exposed only through an internal ClusterIP Service and SHALL require valid database credentials for network connections. The administrative UI and public access SHALL remain unavailable.

#### Scenario: Private token holder

- **WHEN** a private client presents the valid Hermes token
- **THEN** it can retain, recall, reflect and check operation status for the Hermes bank through the shared HTTPS gateway

#### Scenario: Unauthorized caller

- **WHEN** a caller lacks a valid token
- **THEN** reads and writes fail without exposing or changing memory, including through direct service access

#### Scenario: Database authentication

- **WHEN** a client connects through the internal PostgreSQL Service with missing or invalid database credentials
- **THEN** PostgreSQL rejects the login

#### Scenario: Credential failure

- **WHEN** credentials are missing, empty or stale at release
- **THEN** release verification fails without disclosing values or enabling anonymous access

### Requirement: Personal memory

Hindsight SHALL retain, semantically recall and reflect on a dedicated personal bank using CPU-local BGE-M3 embeddings and OpenAI language processing.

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
