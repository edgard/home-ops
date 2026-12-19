# Proposal

## Why

The owner should be able to ask a personal assistant for help from a phone, close the laptop and later continue a delegated coding task in T3 Desktop with the original thread and working files. Hosting both services in Kubernetes keeps that workflow available independently of a workstation.

## What Changes

- Run Hermes Agent with its own Chromium desktop, persistent memory, schedules and authenticated access from Hermes Desktop, the web and a private Telegram chat.
- Run a headless T3 Code environment with Codex, Git repositories and development tools. Pair T3 Desktop and support independent interactive sessions in the same environment.
- Connect Hermes to T3's native MCP endpoint. Launch each independent assignment in a separate worktree, report its thread identity and let the owner take over.
- Use the linked OpenAI API organization's grant for eligible Hermes usage and a separate ChatGPT sign-in for Codex. Keep credentials and spend controls independent.
- Protect both services with private HTTPS, restricted network access, separate storage and the existing backup process.
- Install a dedicated Talos seccomp profile for the T3 server and workspace check so Codex can create its own Linux sandbox without privileged mode.

Grafana and Kubernetes MCP, cluster credentials, automated remediation and additional orchestration services are deferred.

## Capabilities

### New Capabilities

- `personal-assistant` covers private conversations, scheduled work, browser takeover and durable assistant state.
- `remote-coding` covers remote interactive coding, safe delegation from Hermes, human handoff and durable coding state.

### Modified Capabilities

None.

## Impact

Adds two selfhosted applications under `apps/selfhosted/hermes` and `apps/selfhosted/t3`, two private routes, separate appdata claims, workload secret mappings and uptime inventory entries. The implementation needs a reproducible T3 runtime and verification of browser and Codex isolation on Talos. Existing clients can keep their local projects and history. No migration of workstation profiles is required.
