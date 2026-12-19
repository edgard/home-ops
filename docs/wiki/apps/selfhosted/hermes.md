# Hermes Agent

Purpose: run a private personal assistant with its own desktop and delegate coding to [T3 Code](t3.md).
Status: current. Reviewed against: `aceee851` and this revision.

## Enrollment and spending

Before deployment, verify the linked API organization and remaining
[credit grant](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions).
Create a dedicated project there. Set the owner's monthly project limit and turn on
[hard enforcement](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform).
Enforcement can lag. Grants are pooled across the organization, renewal can differ
from a calendar month and other available funds may cover excess usage. Leave
automatic purchases off. Confirm the selected model is available. Check both
assistant and auxiliary usage in that project. Keep the ChatGPT sign-in in T3.

Create one Homelab Password item per [ExternalSecret mapping](../../../../apps/selfhosted/hermes/manifests/hermes-credentials.externalsecret.yaml)
using its built-in password field and the `workload` tag. Use the project API key,
an independent signing secret from 32 random bytes encoded in base64, the Webapp
password hash, a dedicated Telegram bot token and the owner's positive numeric
Telegram ID. Keep the plaintext Webapp login in Personal with username `owner`.
Generate the hash privately with [the pinned image's hash_password helper](https://github.com/NousResearch/hermes-agent/blob/v1.0.7/plugins/dashboard_auth/basic/__init__.py).
Pass the password through standard input to a disposable offline container and
transfer the full scrypt string, including dollar signs, directly to the hash item.
Keep passwords, hashes, tokens and authorization links out of logs and Git.

The [managed configuration](https://hermesagent.com/docs/user-guide/managed-scope)
and managed `.env` are read-only files under `/etc/hermes`. They override the
corresponding settings on the claim without replacing the user's other settings.
Use [secret refresh](../../operations/secrets-maintenance.md) after rotation.
Confirm the reloader replaces the pod and the previous login fails. Inspect any
restored home for extra providers, logins, MCP servers and Telegram approvals
before starting it. Pairing grants can independently admit a user.

## Access and browser control

Connect Hermes Desktop or a browser to [Hermes](https://hermes.edgard.org) over
the LAN or Tailscale. Envoy handles private HTTPS. The pod's Caddy proxy sets
the HTTPS scheme and forwards WebSockets to the gateway on loopback. The external
Webapp URL requires sign-in even on that bind. Keep this single-password login
private. Verify Secure cookies and denial of anonymous reads of `/api/sessions`.
The [uptime probe](../../architecture/uptime.md) checks only `/api/health`.

The [desktop image](https://hermesagent.com/docs/user-guide/features/bot-screen)
starts its supervisor as root and runs the gateway as the image's Hermes user.
Open **Screen** from the agent, select **Take over** to sign in, then **Hand back**
and tell Hermes to continue. A dropped connection can leave control with you.
Reconnect before handing back. Browser state belongs to this agent. Its tools
and screen share one OS user, so use only accounts appropriate for this assistant.
The Service exposes neither VNC nor browser debugging.

Create a separate bot with BotFather. Disable group joins and guest access.
Never reuse the monitoring bot. The [Telegram adapter](https://hermesagent.com/docs/user-guide/messaging/telegram)
uses outbound polling. The owner ID identifies both the user and the private
chat. Check an owner message with the laptop offline and verify other senders
and groups receive no reply or pairing code. Review **Scheduled Jobs**, including
the intended time zone and destination. Test one harmless run before relying
on unattended delivery.

## Delegate coding

Verify an independent T3 Desktop coding session first. The [network initializer](../../../../apps/selfhosted/scripts/agent-network.sh)
denies unrelated private destinations, including the shared Gateway. A local
name override targets the dedicated T3 Service. Only the public issuer
certificate is projected for trust. If T3 or its trust check failed at startup,
normal chat remains available. Check the Service address, certificate and
network init log, then replace the Hermes pod once T3 is ready.

Use two private terminals on the same machine as the paired T3 browser. Forward
the temporary loopback OAuth callback in the first, then start login in the second.

```sh
kubectl --context admin@homelab -n selfhosted port-forward deployment/hermes 27890:27890
kubectl --context admin@homelab -n selfhosted exec -it deployment/hermes -c app -- hermes mcp login t3
```

Open the indicated T3 authorization page privately and grant **Supervised**.
Stop forwarding after the callback. Use `/reload mcp` to refresh a running
session and verify the configured tool allowlist. T3 grants apply across
the environment. Enroll only trusted projects and conversations. Renew with
the same steps when the [30-day authorization](https://t3.codes/docs/outside-agents)
expires. Revoke in T3 under **Settings → Sharing & access** and verify Hermes
loses access while Desktop still works.

Give Hermes the enrolled project and its verified remote default branch.
Check that a delegated task returns a thread ID and opens in a separate
worktree. Approve edits in T3. After handoff, continue in the same Desktop
thread. If launch status is uncertain, reconcile the thread list and worktree
before resubmitting. Scheduled polling and extra MCP connections are outside
this setup.

## Recovery and withdrawal

The retained [appdata claim](../../../../apps/selfhosted/hermes/values.yaml)
contains conversations, schedules, memory, browser cookies and MCP grants.
Verify a completed Velero DataUpload and snapshot ID for the claim. Follow
[isolated recovery](../../operations/velero-recovery.md#restore-one-claim-from-the-local-store)
using the Hermes instance label. Inspect a fresh copy without the gateway,
outbound network, polling or job execution. Verify a known conversation,
memory, next scheduled run and browser profile. Review outstanding T3 tasks
and revoke stale logins before enabling a single writer.

To withdraw, pause schedules, revoke T3 access and use GitOps to remove the
route and scale the gateway to zero. Retain the original claim. To roll back,
restore compatible settings and image or use a verified pre-upgrade copy if
the on-disk format changed. Confirm authentication and a single scheduled
delivery after cutover.

## Sources

- [Application metadata](../../../../apps/selfhosted/hermes/app.yaml) and [workload policy, resources, routes and probes](../../../../apps/selfhosted/hermes/values.yaml)
- [Image startup](https://hermesagent.com/docs/user-guide/docker) and [Webapp authentication](https://hermesagent.com/docs/user-guide/features/webapp-auth) explain supervision and password sessions.
- [Hermes MCP configuration](https://hermesagent.com/docs/user-guide/features/mcp) documents OAuth login and tool filters.

## Related pages

- [T3 Code](t3.md)
- [Networking](../../architecture/networking.md)
- [Credentials](../../architecture/secrets.md)
- [Backup and recovery](../../architecture/backup-recovery.md)
