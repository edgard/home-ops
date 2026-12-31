## Context

`ansible/roles/hermes_guest/tasks/user.yml` copies `files/hermes.yml` with `force: false`. Seed changes reach new profiles only.

## Goals / Non-Goals

Remove the repository's auxiliary effort policy. Do not prescribe a wire value, assume inheritance from chat or change the adaptive plugin or Codex configuration.

## Decisions

Keep only `free_only: true` under `auxiliary`. Omit empty maps and explicit nulls so Hermes resolves missing settings normally. Limit owner edits to `reasoning_effort` under these former seed keys:

- `vision`, `compression`, `approval`, `mcp`, `title_generation`, `tts_audio_tags`, `voice_chat`
- `triage_specifier`, `kanban_decomposer`, `profile_describer`, `goal_judge`, `group_router`, `curator`, `monitor`

## Risks / Trade-offs

- A deliberate medium choice looks identical to the seed → require owner confirmation per path. Avoid bulk deletion or profile replacement.
- Runtime defaults and caller overrides can mask changes → use the role's pinned Hermes with synthetic profiles, no credentials or network and a stub transport. Compare final Codex Responses payloads for old, new and migrated profiles against a free-only control. Check route and reasoning field presence and value for ordinary auxiliary work, automatic titles and main chat with scoring unavailable and with a stub decision. Record observed differences without promising savings or a fixed auxiliary effort.

## Migration Plan

1. For an existing profile, have the owner privately review `~/.hermes/config.yaml`. Stop on ambiguous YAML or conflicting free-only policy. Record only confirmed paths and prior values.
2. Remove exact string `medium` matches at those paths and prune only newly empty task maps. Preserve file permissions, comments and sibling settings. Review the scoped diff privately and reload Hermes.
3. To roll back, restore recorded pins only where still absent, preserving later edits. Stop on conflicts, reload and verify. Revert the seed change separately for future profiles.
