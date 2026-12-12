# credential-delivery Specification

## Purpose

Ensure scoped operator credentials reach the intended applications and errors never disclose their contents.

## Requirements

### Requirement: Scoped provider checks

Preflight SHALL require the intended single vault and nonempty values for every field required by the operation, without disclosing values.

#### Scenario: Empty workload field

- **WHEN** full preflight reads an empty non-Git field
- **THEN** it rejects the credential before mutation and emits no provider payload

#### Scenario: Limited operation

- **WHEN** claim preparation requests repository authentication
- **THEN** only the required Git fields are read

### Requirement: Deployment intent

Refresh SHALL require matching store, remote mappings, target and effective template semantics before forcing delivery.

#### Scenario: Stale Velero template

- **WHEN** the cloud key exists but its credentials template differs from the committed one
- **THEN** the consumer cannot pass verification until corrected

#### Scenario: Equivalent defaults

- **WHEN** API defaults and mapping order differ without changing effective behavior
- **THEN** the comparison accepts the resource

#### Scenario: Ambiguous inputs

- **WHEN** unsupported or duplicate mappings prevent verification
- **THEN** refresh fails closed

### Requirement: Fresh target keys

Verification SHALL require a fresh Ready result for the requested resource and populated expected output keys within the reconciliation deadline.

#### Scenario: Fresh update

- **WHEN** UID, generation and request annotation match, synced version advances and refresh time meets the request threshold
- **THEN** verification succeeds only after every required target key has nonempty decoded data

#### Scenario: Implicit workstation targets

- **WHEN** backup-workstations or backup-workstation-sources omits the target block
- **THEN** verification compares equivalent implicit and explicit names and checks the same-named Secret in backup-system using the declared data keys

#### Scenario: Template outputs

- **WHEN** a template combines accessKey and secretKey into cloud
- **THEN** preflight checks both provider inputs and delivery requires populated cloud output without requiring those inputs as output keys

#### Scenario: Stale result

- **WHEN** the object was replaced, an earlier sync is still Ready or a target key is empty
- **THEN** the command cannot report success and reports a sanitized failure on timeout

### Requirement: Recoverable rotation

Rotation SHALL renew clients and verify delivery after replacement or restoration, preserving concurrent edits.

#### Scenario: Ambiguous write

- **WHEN** replacement fails verification and the original Secret still contains this operation's replacement
- **THEN** restore the prior token conditionally, renew clients, verify restoration and report replacement failure

#### Scenario: Concurrent edit

- **WHEN** the Secret UID changes or the token belongs to another update
- **THEN** no rollback overwrites the new credential and the operator receives a failure

#### Scenario: Restoration unconfirmed

- **WHEN** delivery with the restored token cannot be verified
- **THEN** the failure distinguishes unverified recovery from verified rollback

#### Scenario: Replacement succeeds

- **WHEN** a conditional token update succeeds and renewed clients pass fresh reconciliation
- **THEN** rotation reports success without changing unrelated Secret keys or restoring the old token

#### Scenario: Replacement never reached the store

- **WHEN** a write fails ambiguously and the same Secret still holds the previous credential
- **THEN** the operation verifies the previous credential without overwriting it and reports replacement failure
