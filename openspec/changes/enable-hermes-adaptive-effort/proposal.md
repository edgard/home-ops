# Proposal

## Why

Fixed medium effort treats a quick lookup and a difficult investigation alike. Let Hermes vary effort per turn while keeping ChatGPT responsible for every answer.

## What Changes

- Seed a pinned adaptive effort plugin on new VMs and offer an explicit owner migration for existing profiles.
- Let Jev score eligible turns within low–high bounds. Preserve manual control and medium operation without a scorer.
- Document external text sharing, optional enrollment, verification and reversal.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hermes-workstation` gains optional effort scoring with independent ChatGPT sessions and existing recovery guarantees intact.

## Impact

The guest role, operator sign-in guidance and workstation checks change. Jev adds an external data recipient, latency and possible cost. Codex CLI, model credentials and cluster secret delivery stay unchanged.
