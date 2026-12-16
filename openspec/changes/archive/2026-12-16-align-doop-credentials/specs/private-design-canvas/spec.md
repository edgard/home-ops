# Spec Delta

## ADDED Requirements

### Requirement: Workload passwords

Doop service credentials SHALL have individual Password items in Homelab, tagged `workload` and named with the `doop_` prefix and a descriptive lowercase underscore-separated suffix. A personal login SHALL remain outside that vault.

#### Scenario: Organize existing credentials
- **WHEN** an operator replaces a grouped note with named Password items
- **THEN** the database password, signing secret and encryption keys resolve to their original values without changing sign-in
