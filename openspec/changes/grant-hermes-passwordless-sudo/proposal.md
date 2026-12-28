# Proposal

## Why

The dedicated VM owner approved unrestricted guest administration by Hermes without an interactive password. The current commissioning guide expects sudo to fail.

## What Changes

- **BREAKING** Treat code running as `hermes` outside confinement as guest-root trusted. Grant passwordless sudo for all commands as any user and group.
- Keep the password locked, SSH key-only and Docker rootless. Preserve Codex sandbox policy and separate cluster enrollment.
- Revise commissioning, rollback and recovery guidance to reflect this trust decision.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hermes-workstation` gains an explicit local administration requirement for the dedicated guest.

## Impact

Affects the Ansible `hermes_guest` role and workstation, credentials and backup documentation. No changes to other machines, cluster permissions, credential delivery or backup formats.
