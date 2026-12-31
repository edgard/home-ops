# Design

## Context

The guest role installs pinned catalog plugins and seeds Hermes and Codex files with `force: false`. Removing a catalog entry leaves installed copies and owner settings intact.

## Goals / Non-Goals

Keep effort selection local to each tool. Leave auxiliary migration, Codex sign-ins, provider selection and remote key management independent.

## Decisions

- Remove the adaptive pin and profile entry together. Disabling scoring alone would still install the plugin and retain its configuration.
- Set `agent.reasoning_effort: high` in the initial profile. Seed Codex `model_reasoning_effort` and `plan_mode_reasoning_effort` independently as `"high"`. Keep only `free_only: true` under `auxiliary`. A global override could affect auxiliary requests or suppress explicit choices.
- Document owner cleanup instead of enforcing it on reprovisioning. Only the owner can distinguish custom settings from old defaults.

## Risks / Trade-offs

- High effort may increase latency and plan usage → preserve explicit effort choices.
- An existing gateway may retain scoring state → stop it before cleanup and verify a single gateway after restart.

## Migration Plan

1. Ship the fresh defaults and owner guidance together. For an existing profile, confirm scope privately and record prior values or absence for the three effort keys. Stop on ambiguous ownership.
2. For plugin or key cleanup, drain and stop the gateway, then disable and uninstall only the adaptive plugin, clear its entry and enablement, unset only the local Hermes `TYPESAFE_API_KEY` if present and set the three owner-approved defaults to high. Never print or back up the key or replace the environment file.
3. Reload for Hermes configuration alone. Fully restart after plugin or environment changes. Open fresh Codex sessions and verify all three high defaults, absence of the plugin and key by presence checks, and no scorer traffic. Leave remote revocation to the owner separately.
4. To roll back effort, restore recorded settings only where unchanged since migration. Revert seed changes separately through review. Never restore scorer secrets from backups.
