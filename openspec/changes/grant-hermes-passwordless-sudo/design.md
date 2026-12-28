# Design

## Context

`ansible/playbooks/hermes-guest.yml` connects as `debian` with privilege escalation. The guest role locks the Hermes password, rejects privileged groups and checks subordinate IDs. The workstation wiki expects denied sudo and the credentials wiki describes an unprivileged user.

## Goals / Non-Goals

Make local administration repeatable on fresh and existing guests. Keep normal tools running as `hermes`, system Docker masked and SSH root login disabled. Leave projects-only runs, Codex sandbox restrictions, backup transfer access and Kubernetes enrollment alone.

## Decisions

- Ensure the sudo package is present. After account checks in the full role, use a dedicated, atomically installed drop-in with the exact rule and metadata in the delta. Group membership would violate existing checks and a command allowlist would narrow the approved grant.
- Validate the candidate with `/usr/sbin/visudo -cf %s` before replacement. Check the combined policy with `visudo -c` before and after installation and test effective access as Hermes. A valid fragment alone cannot prove inclusion or precedence.

## Risks / Trade-offs

- Guest takeover → Treat unrestricted gateway commands, plugins, scheduled jobs and checkout scripts as root-capable. Root can alter local safeguards, read guest credentials and use any enrolled cluster access. Review code before execution.
- Forged recovery data → Guest root can alter the publisher, selected files and manifest together. Matching hashes and offsite copies cannot prove a clean source. After suspected compromise isolate the VM, revoke exposed access from a trusted system, rebuild from trusted sources and review a known-good generation offline. Keep routines paused through review, fresh enrollment and single-gateway verification.

## Migration Plan

1. Retain independent `debian` access. Check for an existing unmanaged file before adoption. Apply the full role and verify the scenarios, then repeat for idempotence.
2. On failure or withdrawal, stop reconciliation of the grant and explicitly remove the managed file or restore the previous policy via the administrator. Reverting the role alone leaves the file behind. Run `visudo -c`, invalidate cached authorization and confirm `sudo -n true` fails as Hermes while administrator access and rootless Docker still work.
3. Removal cannot terminate existing root processes or undo persistence. Use the compromise recovery procedure if trust is lost.
