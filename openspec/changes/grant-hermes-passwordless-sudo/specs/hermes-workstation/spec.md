# Spec Delta

## ADDED Requirements

### Requirement: Dedicated guest administration

On the dedicated Hermes VM, provisioning SHALL grant only `hermes` the new unrestricted passwordless sudo rule via `/etc/sudoers.d/hermes`, owned by `root:root` at mode `0440`, containing exactly `hermes ALL=(ALL:ALL) NOPASSWD: ALL`. The account SHALL retain its locked password and existing group restrictions.

#### Scenario: Fresh or repeated provisioning

- **WHEN** an operator checks a new SSH session and the gateway terminal as `hermes` without cached sudo authorization
- **THEN** the session starts with a nonzero UID and `sudo -n id -u` returns `0` in both
- **AND** the effective policy permits all commands as any user and group without authentication

#### Scenario: Ordinary container work

- **WHEN** Hermes runs Docker without sudo after provisioning
- **THEN** Docker reports rootless mode on the user socket, the system Docker socket is absent and Hermes belongs to neither the sudo nor docker group

#### Scenario: Invalid policy

- **WHEN** the proposed rule fails syntax validation
- **THEN** provisioning fails and preserves the previous policy

#### Scenario: Restore from an uncertain source

- **WHEN** a recovery archive passes integrity checks but the source guest may have been compromised
- **THEN** the operator must establish trust independently before executing restored skills or enabling schedules
- **AND** guest sudo policy comes from trusted provisioning and is never imported from the archive
