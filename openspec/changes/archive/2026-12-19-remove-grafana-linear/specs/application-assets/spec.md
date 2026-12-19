# Spec Delta

## MODIFIED Requirements

### Requirement: Monitoring payload compatibility

Provisioned dashboards, rules, Telegram delivery and notification policies
SHALL remain stable across asset changes. Grafana SHALL retire Linear delivery
on both fresh installations and restored databases.

#### Scenario: Dashboard provisioning

- **WHEN** the same dashboard is regenerated
- **THEN** UID, panel IDs, layout, queries, variables, links and datasource references are preserved

#### Scenario: Repeated notification

- **WHEN** Grafana evaluates firing and resolved notifications
- **THEN** only the existing Telegram integration handles delivery with its original template, grouping, repeat interval and mute policy

#### Scenario: Administrative resolution

- **WHEN** Grafana closes an alert for an administrative reason
- **THEN** Telegram reports the closure without claiming recovery or updating an external issue

#### Scenario: Restored receiver

- **WHEN** Grafana provisions a database containing the former Linear integration
- **THEN** it removes that receiver while keeping Telegram and the existing Slack removal
- **AND** the deployment runs without the relay or its dedicated credential and leaves upstream data intact
