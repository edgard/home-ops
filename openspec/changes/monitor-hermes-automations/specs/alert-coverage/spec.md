## ADDED Requirements

### Requirement: Independent Hermes automation coverage

Grafana SHALL emit only one additional instance, `hermes-automation`, in `hermes-health` after explicit enrollment in a separate reviewed Git change. It SHALL retain five-minute confirmation, generic Telegram routing and all other alert semantics.

#### Scenario: Default or withdrawn enrollment

- **WHEN** enrollment is off, even with incoming samples
- **THEN** the automation target is absent

#### Scenario: Complete report

- **WHEN** enrolled outside maintenance and all four latest samples from the external one-minute user timer have exactly `instance="hermes"` and ages from 0 through 150 seconds
- **AND** these event timestamps are positive and nonfuture with ages at most the listed limits, and the push flag equals zero
- **THEN** the automation result is 0

| Series | Required value |
| --- | --- |
| `home_ops_hermes_scheduler_heartbeat_timestamp_seconds` | At most 5 minutes old |
| `home_ops_hermes_intake_success_timestamp_seconds` | At most 30 minutes old |
| `home_ops_hermes_safety_success_timestamp_seconds` | At most 75 minutes old |
| `home_ops_hermes_push_failure` | Exactly 0 |

#### Scenario: Incomplete or invalid report

- **WHEN** enrolled outside maintenance and any correctly labeled guest health or automation sample is fresh, even with a failing value
- **AND** one or more required inputs are absent, never seen, stale, mislabeled or invalid
- **THEN** the target returns 2 once per evaluation regardless of defect count
- **AND** wrong or extra labels contribute neither presence nor success

#### Scenario: Total guest silence

- **WHEN** enrolled outside maintenance and neither guest reporter has a correctly labeled sample within 150 seconds
- **THEN** the target returns 1, preserving prior state while existing guest alarms own the outage

#### Scenario: Corroborated maintenance

- **WHEN** enrolled and both capture suspension and successful kube-state-metrics scrape are fresh under the existing 90-second guest gate
- **THEN** the target returns 0 even during silence or failure
- **AND** normal evaluation resumes if either condition lapses

#### Scenario: Content-free reporting

- **WHEN** the timer reports or Grafana notifies
- **THEN** only the four numeric signals and fixed instance are imported for automation, and no job identifiers, messages, payloads, logs or secrets enter telemetry or notifications
