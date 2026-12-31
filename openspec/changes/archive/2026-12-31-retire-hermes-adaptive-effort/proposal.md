# Retire Hermes adaptive effort

## Why

Jev scoring can send task text to a third party and requires a separate key. A high main chat default removes that dependency and makes effort predictable.

## What Changes

- **BREAKING** Remove the adaptive plugin, Jev scoring and scorer key enrollment from the supported setup.
- Default Hermes main chat to high on the existing ChatGPT route. Add no provider or fallback.
- Give owners a selective cleanup path for existing installations and the local scorer key.
- Seed Codex CLI `model_reasoning_effort` and `plan_mode_reasoning_effort` independently at high.
- Preserve free-only auxiliary routing, caller choices and unrelated settings.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hermes-workstation` replaces adaptive scoring with high defaults for main chat, Codex CLI and Plan mode and separates auxiliary effort from chat.

## Impact

The change affects the Hermes guest role, workstation runbook and secrets guidance. Existing profiles require owner action. Remote credentials and provider accounts are outside scope.
