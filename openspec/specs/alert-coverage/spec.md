# alert-coverage Specification

## Purpose

Detect missing scrape, application and backup telemetry while preserving intentional suspension and avoiding duplicate outage notifications.

## Requirements

### Requirement: Durable scrape coverage

Grafana SHALL evaluate every configured scrape independently of previous samples.

#### Scenario: An expected target is absent for more than an hour

- **WHEN** a configured scrape has no fresh available samples for two minutes
- **THEN** the scrape rule identifies the target even if it has never reported

### Requirement: Application coverage

Grafana SHALL detect an absent application metric while the Argo CD controller is reporting its root Application.

#### Scenario: One Application stops reporting

- **WHEN** one expected Application metric is missing for 15 minutes while the controller is available
- **THEN** the alert names that Application

### Requirement: Backup input coverage

Grafana SHALL distinguish an unavailable backup monitoring input from a fresh report of an intentionally suspended CronJob.

#### Scenario: Shared exporter disappears

- **WHEN** kube-state-metrics stops reporting
- **THEN** the backup rule shows unavailable input and the scrape rule owns the outage notification

#### Scenario: A backup CronJob is intentionally suspended

- **WHEN** fresh input reports the expected CronJob as suspended
- **THEN** the backup rule does not raise an overdue alert for that CronJob
