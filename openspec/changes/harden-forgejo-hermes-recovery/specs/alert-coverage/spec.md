## ADDED Requirements
### Requirement: Verified post-boot freshness
Hermes capture health SHALL use source UTC from the last fully verified export, strictly after the latest boot and within the capture deadline.
#### Scenario: Late Job completion
- **WHEN** a Job finishes after reboot with pre-boot data, verification fails or boot or source time is missing, stale or future
- **THEN** completion cannot clear the gap and monitoring reports overdue or missing evidence
### Requirement: Private Webapp availability
Outside fresh explicit suspension, monitoring SHALL independently require a direct anonymous 401 from https://hermes.edgard.org/api/sessions with certificate and hostname verification and no redirect following.
#### Scenario: Healthy guest with broken access
- **WHEN** TLS fails, the route redirects or returns another status, or probe results fail or disappear even from first deployment
- **THEN** sustained failure or absence raises a named Hermes route alert despite healthy guest metrics
#### Scenario: Hold evidence expires
- **WHEN** fresh explicit capture suspension ends or becomes unknown
- **THEN** route and capture evaluation resume without silent suppression and missing hold input is visible while unrelated checks continue throughout
