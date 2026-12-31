## Why

Fourteen Hermes auxiliary tasks pin medium effort independently of main chat. Removing these pins lets Hermes choose task defaults while the owner retains control of existing profiles.

## What Changes

- Seed only `auxiliary.free_only: true` and document an opt-in migration for matching legacy values.
- Verify outgoing requests offline and document selective rollback.
- Preserve main medium effort, adaptive scoring, routing, authentication and independent Codex CLI and Plan settings.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hermes-workstation` — define auxiliary defaults and owner-controlled removal of legacy pins.

## Impact

Affects the `hermes_guest` profile seed and Hermes workstation guide. No dependency, provisioning policy or infrastructure changes.
