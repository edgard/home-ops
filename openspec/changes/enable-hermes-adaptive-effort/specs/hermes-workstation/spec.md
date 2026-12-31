## ADDED Requirements

### Requirement: Owner-controlled effort scoring

Hermes SHALL support a pinned adaptive effort plugin without requiring scorer enrollment. Routine provisioning SHALL preserve existing owner choices.

#### Scenario: Fresh profile

- **WHEN** a new VM is provisioned
- **THEN** the pinned plugin is enabled with automatic scoring configured and Hermes can start without a key

#### Scenario: Owner migration

- **WHEN** an existing owner opts into migration
- **THEN** only the selected plugin and its settings change, preserving unrelated settings, plugins, sessions and schedules

#### Scenario: Optional enrollment

- **WHEN** the operator enrolls or rotates `TYPESAFE_API_KEY`
- **THEN** only the Hermes profile receives the scorer secret and its value stays out of Git, logs, chat and recovery exports

### Requirement: Bounded ChatGPT reasoning effort

Hermes SHALL keep ChatGPT `openai-codex/gpt-6.3-astra` on Codex Responses with medium default effort and no fallback provider. Jev SHALL only score effort. Automatic changes SHALL stay between low and high inclusive.

#### Scenario: New eligible turns

- **WHEN** successive eligible turns arrive on the enrolled route
- **THEN** each can receive a new effort decision using current task text without earlier dialogue or a continuation vote
- **AND** even an above-high score or repeated tool error cannot raise automatic effort above high

#### Scenario: Manual control

- **WHEN** the owner turns scoring off for a conversation or Hermes detects a manual effort change
- **THEN** scoring and rewrites stop for that conversation until re-enabled or the manual detection state resets

#### Scenario: Scorer unavailable

- **WHEN** the key is absent or scoring times out, fails or returns an invalid decision
- **THEN** the original request proceeds unchanged at medium by default, preserving explicit effort even on a failed-goal retry
- **AND** ChatGPT authorization or quota failure still stops the operation without switching providers or borrowing Codex credentials
