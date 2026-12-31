## ADDED Requirements

### Requirement: Auxiliary effort defaults

Fresh Hermes profiles SHALL retain `auxiliary.free_only: true` and leave auxiliary reasoning effort to Hermes task defaults and explicit caller choices. Main chat SHALL retain medium default effort and existing adaptive behavior. Codex CLI and Plan mode SHALL retain their independent medium defaults.

#### Scenario: Fresh profile requests

- **WHEN** an auxiliary task runs against the fresh profile
- **THEN** its request uses the same effort behavior as the pinned Hermes release without a task effort setting, including any caller override
- **AND** the main model route and fallback restrictions remain unchanged

### Requirement: Owner-controlled auxiliary migration

Routine provisioning SHALL preserve existing profiles. An owner MAY opt in to removing only confirmed legacy `reasoning_effort: medium` values from the fourteen previously seeded auxiliary tasks. Migration SHALL preserve all other preferences and support selective rollback.

#### Scenario: Mixed owner settings

- **WHEN** the owner selects legacy pins in a profile containing custom task options, other efforts and additional tasks
- **THEN** only selected matching pins and their newly empty task maps disappear
- **AND** free-only routing, unrelated options, plugins and independent Codex settings remain intact

#### Scenario: Repeat or roll back

- **WHEN** the owner repeats the migration with the same selection
- **THEN** no further changes occur
- **AND** rollback restores only removed values without overwriting subsequent owner edits
