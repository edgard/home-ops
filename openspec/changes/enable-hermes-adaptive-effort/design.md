# Design

## Context

`ansible/roles/hermes_guest` seeds `files/hermes.yml` once. `tasks/user.yml` gates catalog installs on the missing completion marker. The owner controls subsequent changes. Both tools have independent ChatGPT sessions.

## Goals / Non-Goals

Vary only Hermes request effort. Keep `agent.reasoning_effort` medium, `openai-codex/gpt-6.3-astra` on `codex_responses`, borrowing disabled and all fallback lists empty. Leave Codex CLI and Plan mode at their separate medium defaults.

## Decisions

Add the bare catalog ID to `hermes_guest_plugins`. It matches the installed directory, so the existing first-install loop and `plugin.yaml` guard apply. The guard skips existing manifests without checking revision or enablement. Inspect interrupted installs before retrying.

```sh
hermes plugins install hermes-adaptive-effort --ref cab51fc826307e44d7c419d4461bc5bba481de76 --yes-deps --enable
```

Seed flat, typed [plugin settings](https://github.com/atostivint/hermes-adaptive-effort/blob/cab51fc826307e44d7c419d4461bc5bba481de76/docs/CONFIGURATION.md) in [the initial profile](../../../ansible/roles/hermes_guest/files/hermes.yml) under `plugins.entries.hermes-adaptive-effort.settings`. Disable trials on unlisted routes. A local failed-goal marker can raise effort one step even on a judge error. The high ceiling covers both goal and tool retries. Send no dialogue history, target context or continuation question.

The exact entry lets auto reconsider Astra each user turn and reuse the decision during tool calls. It does not restrict all scoring to that model. Keep auxiliary efforts and internal overrides intact. Registered children inherit the model unless overridden and stay unscored. Cron can run as a parent with inherited or overridden settings. Treat job text as exposed until hook coverage is verified. Check auxiliary and scheduled paths independently before enrollment.

## Risks / Trade-offs

Scorer failure takes precedence over escalation. In a synthetic Astra turn, a prior high decision followed by a failed-goal retry with a scorer timeout passed through the incoming medium effort.

- External disclosure → Jev can receive up to 4,000 characters of current task text plus scoring instructions and level names. Zero history and votes still expose pasted content. Keep target context off. Review jobs and disable scoring before sensitive work. Expect scorer cost, latency and possible prefix cache replay.
- Manual detection → First observations on a session or route and choices equal to last read or written effort can escape detection. Use `/hae off here` before manual work, check `/hae status`, then `/hae auto here` to resume. Persistent chat overrides outrank process commands. Clear with `/hae default here`.
- Guest trust → Plugins share owner privileges. Restrict the API-key exception to scoring. Use private operator sign-in and a scoped 1Password read of only `TYPESAFE_API_KEY` over verified SSH stdin into owner-only `~/.hermes/.env` (0600), preserving other entries. Never use arguments, tracing, Git, chat, logs, provisioning or exports for the value. Skip enrollment freely. Re-enroll after recovery.

## Migration Plan

1. On existing profiles privately preserve prior plugin state, verify model and fallback settings, then follow the [owner procedure](../../../docs/wiki/apps/workstations/hermes.md#adaptive-effort). Stage the keyless settings as one typed mapping with `hermes config set` only for an absent entry. Skip writes for an identical entry and stop on conflicts. Verify settings before installing or enabling. Leave the marker and other owner state intact.
2. Restart `hermes-gateway.service` at idle via independent access and reopen CLI sessions. Verify one gateway and medium behavior before optional enrollment. Stop at idle before key changes, then start again.
3. For rollback disable the plugin, remove only its key and restore the prior plugin entry and version or uninstall the new addition. Restart, confirm medium and no scorer traffic. Revert fresh defaults separately because provisioning preserves owner state.
