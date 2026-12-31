# Spec Delta

## REMOVED Requirements

### Requirement: Owner-controlled effort scoring

**Reason**: The workstation no longer supports adaptive scoring or Jev enrollment.
**Migration**: Omit the plugin on fresh installs. Existing owners can remove it, its settings and the local scorer key selectively.

### Requirement: Bounded ChatGPT reasoning effort

**Reason**: A high default replaces medium and automatic per-turn decisions.
**Migration**: Set main chat effort to high on the existing ChatGPT route and retain explicit overrides.

## ADDED Requirements

### Requirement: High main chat effort without scoring

Fresh and migrated Hermes profiles SHALL default main chat to high on ChatGPT `openai-codex/gpt-6.3-astra` via Codex Responses. They SHALL operate without `hermes-adaptive-effort`, Jev, a scorer key or any replacement scorer or provider.

#### Scenario: Fresh workstation

- **WHEN** a new workstation is provisioned
- **THEN** the adaptive plugin is neither installed, enabled nor configured and no scorer credential is requested or provisioned

#### Scenario: Main chat requests

- **WHEN** a main chat turn starts or retries
- **THEN** Hermes uses high unless explicitly overridden and sends no text to an effort scorer

#### Scenario: ChatGPT unavailable

- **WHEN** ChatGPT authorization fails or quota runs out
- **THEN** the operation stops without borrowing Codex credentials, switching providers or falling back to API billing

### Requirement: High Codex defaults

Fresh and owner-migrated Codex configurations SHALL default both `model_reasoning_effort` and `plan_mode_reasoning_effort` to `"high"` while preserving ChatGPT login, model, approval and sandbox settings.

#### Scenario: Independent Codex modes

- **WHEN** a new Codex CLI or Plan mode session starts without an override
- **THEN** its own effort setting defaults to high independently of Hermes and the other mode

### Requirement: Owner-controlled retirement

Routine provisioning SHALL preserve existing profiles. Owners SHALL be able to retire scoring locally without exposing credentials or changing unrelated state.

#### Scenario: Existing profile

- **WHEN** the owner opts into retirement
- **THEN** only the adaptive plugin, its enablement and settings and the local Hermes `TYPESAFE_API_KEY` are removed and the owner sets main chat, Codex CLI and Plan mode to high
- **AND** other plugins, preferences, auxiliary tasks, sessions, schedules, unrelated Codex settings and remote credentials remain unchanged

#### Scenario: Apply owner changes

- **WHEN** the owner changes only Hermes configuration
- **THEN** the gateway can reload configuration
- **BUT** plugin or environment changes require a full gateway restart

#### Scenario: Partial or repeated cleanup

- **WHEN** any retired component is already absent
- **THEN** cleanup skips it and repeating completed cleanup makes no changes

## MODIFIED Requirements

### Requirement: Auxiliary effort defaults

Fresh Hermes profiles SHALL seed only `auxiliary.free_only: true` under `auxiliary` and leave auxiliary reasoning effort to Hermes task defaults and explicit caller choices. Main chat SHALL default to high without adaptive scoring. Codex CLI and Plan mode SHALL each default independently to high.

#### Scenario: Fresh profile requests

- **WHEN** an auxiliary task runs against the fresh profile
- **THEN** its request uses the same effort behavior as the pinned Hermes release without a task effort setting, including any caller override
- **AND** the main model route and fallback restrictions remain unchanged
