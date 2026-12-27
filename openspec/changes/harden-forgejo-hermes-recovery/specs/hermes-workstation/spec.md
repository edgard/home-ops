## ADDED Requirements
### Requirement: Application-complete exports
V2 publication, capture and restore verification SHALL require supported Hermes database schemas, canonical sanitized settings, disabled schedules and exact agreement with an independently collected selected source inventory.
#### Scenario: An installed guest still publishes the original format
- **WHEN** the operator explicitly pins V1 before guest cutover or requests legacy recovery
- **THEN** verify the original format, schema, sanitized settings, disabled jobs, bytes and proof without asserting source completeness; never select legacy handling as fallback for V2
#### Scenario: Structurally valid but unusable archive
- **WHEN** a valid SQLite file lacks required tables or columns, settings differ from the allowed shape or a selected database, memory, custom skill, schedule or document is missing or changed
- **THEN** reject the generation without advancing ready state or coverage even with correct ZIP checksums
#### Scenario: Optional state absent at source
- **WHEN** optional stores are absent and required state and all selected entries verify
- **THEN** the export qualifies without fabricated placeholder files
### Requirement: Independent mirror verification
Offsite confirmation SHALL require an uncached restore from the selected receipt-pinned generation and consistent snapshot, stored proof, supplied evidence and receipt.
#### Scenario: Stale local evidence
- **WHEN** cached objects hide missing remote content, proofs disagree, receipt identity differs or export, verification, freeze and publication times are inconsistent
- **THEN** refuse confirmation even if a local restore succeeded
### Requirement: Dedicated renewal target
Renewal SHALL replace only an unchanged, exclusively managed Hermes kubeconfig after candidate verification.
#### Scenario: Matching names conceal unrelated configuration
- **WHEN** references, endpoint, CA, TLS or authentication differ, extra fields exist or the destination changes during renewal
- **THEN** preserve the file byte for byte and report a sanitized conflict
