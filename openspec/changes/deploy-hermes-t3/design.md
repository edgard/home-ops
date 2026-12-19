# Design

## Context

The [proposal](proposal.md) adds two independent Argo CD applications on one Talos node. The [assistant](specs/personal-assistant/spec.md) owns personal context and browser state. The [coding environment](specs/remote-coding/spec.md) owns projects, development credentials and threads. Closing a client leaves the server running. A node outage stops both.

## Goals / Non-Goals

Keep the laptop optional, keep each provider's billing identifiable and make one remote thread the place to inspect, approve and continue work. Limit this release to one owner and one T3 environment. Exclude a public relay, local session import, a custom job queue, cluster administration and any MCP connection other than Hermes to T3.

## Decisions

### Run two independent applications

Use the repository's app-template pattern under `apps/selfhosted`. Each Deployment has one replica, Recreate updates, bounded CPU, memory and temporary storage, a ClusterIP Service and a private HTTPRoute on the existing Envoy HTTPS listener. Preserve the original Host, HTTPS scheme, authorization headers and WebSocket upgrades. Use local readiness checks that detect a failed gateway or server without calling a model. Monitor a safe routed endpoint on each Service through existing discovery.

| Application | Private origin | Requests | Limits | Retained appdata |
| --- | --- | --- | --- | --- |
| Hermes | `https://hermes.edgard.org` | 6 CPUs, 12 GiB | 8 CPUs, 16 GiB | 20 GiB at `/opt/data` |
| T3 Code | `https://t3.edgard.org` | 6 CPUs, 12 GiB | 12 CPUs, 24 GiB | 256 GiB for home, repositories and worktrees |

Use separate claims for independent replacement and recovery. Sharing a home would expose both sets of credentials and allow competing writers.

### Size for a browser session and parallel builds

Hermes is the primary interface. Give its desktop, Chromium and screen sharing the same CPU and memory requests as T3 so both pods have equal CPU weight under contention. T3 can use more spare capacity for parallel builds, tests and language servers. If builds slow down typing, scrolling or browser handoff, reduce build parallelism first.

These are initial per-pod budgets. Split them among concurrent containers, including the T3 TLS sidecar, and check the effective [Kubernetes requests and limits](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) including initialization.

The [Talos host](https://grafana.edgard.org/d/talos/talos-host) and [workload](https://grafana.edgard.org/d/workloads/kubernetes-workloads) metrics cover seven days ending 19 December 2026 at 00:59 CET, sampled each minute. Five-minute CPU busy time was 5.4% at the 95th percentile. Excluding I/O wait, CPU use peaked at 2.8 of 24 logical CPUs. Existing pods' combined working set peaked at 12.9 GiB. Adding the two requests brings scheduled totals to 14.245 of 23.95 CPUs and 28.7 of 62.1 GiB allocatable, about 59.5% and 46.3% respectively.

At both limits the new pods could use 20 CPUs and 40 GiB, leaving roughly 4 CPUs and 22.7 GiB of physical memory for the host, existing workloads and ZFS. At the week's low of 3.9 GiB available, the ZFS ARC held 46.5 GiB and pods used 8.9 GiB. The [ARC can shrink under pressure](https://openzfs.github.io/openzfs-docs/Performance%20and%20Tuning/Module%20Parameters.html), but reclamation takes time. Keep ZFS settings unchanged and verify the budgets under simultaneous load during overnight backups before increasing concurrency.

### Give Hermes its own screen and identity

Start with the versioned [official desktop image](https://hermesagent.com/docs/user-guide/features/bot-screen), reviewed at `v1.0.7-desktop`. Keep the s6 entrypoint, verify its minimal startup permissions and the transition to the unprivileged gateway user. Enable the headed browser and on-demand Agent Screen. Preserve the browser profile with memory, conversations, schedules and MCP authorization. Keep VNC and browser debugging on loopback. Leave the workstation profile untouched.

Expose only the [gateway Webapp](https://hermesagent.com/docs/user-guide/docker) on port 9120 for both Desktop and web clients. Set the private origin and trust only the actual proxy. Reconcile managed settings on an existing volume as well as an empty one. The [image bootstrap](https://github.com/NousResearch/hermes-agent/blob/v1.0.7/docker/stage2-hook.sh) can seed local configuration. Preserve owner state and prevent old credentials in that configuration from overriding rotation.

Use one [private Webapp login](https://hermesagent.com/docs/user-guide/features/webapp-auth) with a password hash and persistent session secret. Keep the personal password in a Personal Login. This avoids an additional identity provider but lacks MFA and requires private ingress. A deployment token alone cannot sign in a browser.

Use a dedicated [Telegram bot](https://github.com/NousResearch/hermes-agent/blob/v1.0.7/apps/docs/content/en/user-guide/messaging/telegram.md) with outbound polling. Restrict both user and chat to the owner's numeric identifiers. Disable group membership, guest access and unsolicited pairing. Do not reuse the notification bot. Review existing pairings before enabling a restored gateway.

### Separate accounts and spending

Use [`openai-api`](https://hermesagent.com/docs/integrations/providers) for Hermes and its auxiliary calls. Confirm the grant in the receiving API organization, create a dedicated project and set an owner-selected enforced spending limit. Disable cross-provider fallback and credential adoption. The [grant](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions) is shared at organization level. Purchased credit can be consumed after it runs out. A calendar-month [spending limit](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform) can lag and its reset can differ from grant renewal. Never enable automatic purchases as part of deployment.

Use individual Homelab Password items tagged `workload` with `hermes_` or `t3_` prefixes and direct ExternalSecret mappings to the relevant workload only. Keep mutable OAuth, browser and pairing state on its owner's claim. Avoid replacing refreshed tokens from a static Secret. Never place keystrokes, keys, authorization codes or private URLs with credentials in Git, routine logs or verification evidence.

### Keep development on the server

Package the complete [T3 Linux CLI distribution](https://github.com/pingdotgg/t3code/releases/tag/v0.1.16) including client and library files in a reproducible versioned development image. Verify the archive checksum and pin Codex CLI, Git, GitHub CLI, OpenSpec, Task, Python and Node tooling. Build separately from the running pod and its credentials. A native background service assumes a host service manager. Kubernetes instead supervises the non-root foreground server.

Use the private origin for the web client, `/ws`, OAuth discovery and `/mcp`. Suppress the [startup pairing output](https://github.com/pingdotgg/t3code/blob/v0.1.16/apps/server/src/startupAccess.ts) including QR data before container log capture. Issue one-use [pairing links](https://github.com/pingdotgg/t3code/blob/v0.1.16/apps/server/src/cli/auth.ts) interactively with the private HTTPS base URL. Pair T3 Desktop directly over LAN or Tailscale. Leave T3 Connect and linked machines off.

Sign in to [Codex CLI](https://t3.codes/docs/providers-codex) on the server with ChatGPT device authorization. Keep `T3CODE_HOME`, `CODEX_HOME`, repositories and worktrees at stable absolute paths on one claim so Git references and environment identity survive replacement. Use repository-scoped Git access. Keep build caches and temporary files disposable.

### Delegate through native MCP

Use the [Hermes OAuth client](https://hermesagent.com/docs/user-guide/features/mcp) against [T3 outside agents](https://t3.codes/docs/outside-agents) at `https://t3.edgard.org/mcp`. Grant Supervised and select only project lookup, thread launch, progress, follow-up and stop tools. This [grant spans the environment](https://github.com/pingdotgg/t3code/blob/v0.1.16/SECURITY.md). Only enroll repositories and conversations appropriate for Hermes to inspect. A project ID selects the target and provides no authorization boundary.

1. Resolve the intended project, ask if ambiguous, and choose the requested base or its remote default branch. Pass the Codex provider, explicit worktree strategy and a unique request ID to [`t3_thread_launch`](https://github.com/pingdotgg/t3code/blob/v0.1.16/apps/server/src/mcp/toolkits/project/tools.ts). The default root checkout would mix independent edits.
2. Return the thread ID and available link immediately. Use bounded waits or read on request. Surface approval requests and failures to the owner. Stop steering when the owner takes over. A direct `codex exec` job would lose the shared T3 thread.
3. Reconcile a lost launch reply against the original request in the same session. If identity remains uncertain, ask before retrying. Reauthorize expired or revoked grants deliberately. Plan for the documented 30-day lifetime. Defer event webhooks and periodic model-driven polling.

### Constrain network and execution

Use the node-managed `profiles/t3-codex.json` seccomp profile only for T3's application and sandbox init container. The standard runtime filter blocks the namespace creation required by Bubblewrap. Keep the pod default for networking, TLS and Hermes. Verify the same profile with a disposable repository before the server starts. A missing profile or failed isolation check must prevent startup.

Disable service-account token automount, host mounts, host networking, runtime sockets and privileged mode. Keep unrelated credentials and cluster tooling out of both homes. Verify [Codex sandboxing](https://learn.chatgpt.com/docs/agent-approvals-security) and Chromium under the selected Talos security contexts before using real accounts. Supervised Codex can pause for edits or command approval. Do not switch to Full access to work around a sandbox failure.

[Local Chromium can reach private hosts](https://hermesagent.com/docs/user-guide/features/browser) and [Flannel alone does not enforce NetworkPolicy](https://github.com/flannel-io/flannel#network-policy). Start with a per-pod network filter installed before application startup by a dedicated init container with only the required network capability and no credentials. Keep that capability out of running containers. Fail startup if enforcement fails. Permit response traffic, cluster DNS and necessary public traffic. Deny new connections to other cluster, node, metadata, LAN and tailnet destinations across IPv4 and IPv6.

Allow Hermes one private HTTPS exception for T3. The shared Gateway address serves many applications, so an IP-only exception would expose all of them. Use a TLS sidecar in the T3 pod and a pod-local DNS override for Hermes pointing to that Service. The owner's browser reaches the same hostname through Envoy.

The existing Gateway issuer is scoped to `platform-system`. Follow the node-exporter pattern with a dedicated [private issuer](https://cert-manager.io/docs/configuration/ca/) in `selfhosted`. Issue the sidecar a certificate for `t3.edgard.org`. Project only the CA's public certificate into Hermes for MCP trust. Keep the CA signing key, Gateway wildcard key and DNS credentials out of both applications. Test trust through OAuth discovery, token exchange and tool calls, including renewal and CA rotation, before using live credentials.

Start Hermes with the private exception closed when T3 resolution or trust is unavailable. An inaccessible T3 endpoint, a stale address or an expired grant should interrupt only delegation. Reconcile the destination and verify TLS before restoring access. If the isolation or trust checks fail on Talos, revise the design before rollout.

## Risks / Trade-offs

- **Untrusted content and code.** Treat pages and repository text as untrusted. Test denial of unrelated network targets and unauthorized writes. Keep approval decisions with the owner. Worktrees separate files but share an account and Git metadata.
- **Sensitive backups.** Cookies, tokens and uncommitted code travel with the claims. Use independent retained `zfs-appdata` claims protected by both Velero schedules. Treat restored sessions as sensitive and revoke or renew stale grants.
- **Interrupted work.** A replacement can interrupt a running turn. Inspect the thread and working tree before retrying. The two snapshots can represent different instants. Reconcile outstanding thread IDs before restarting scheduled work.

## Migration Plan

1. Verify the pinned runtimes, TLS path, network restrictions, startup logs and sandbox behavior with disposable data. Prepare the owner credentials through the existing secret workflow.
2. Deliver both applications through the protected GitOps workflow. Enroll and verify T3 independently, then Hermes. Authorize the MCP connection last. No application depends on the other being ready at startup.
3. Verify a disposable delegation, Desktop takeover, pod replacement and backup coverage. Restore to isolated fresh claims with outbound actions blocked and check state before release.
4. To withdraw, revoke delegation, suspend schedules and polling, withdraw routes and stop writers through GitOps while retaining both claims. Revert to compatible images and configuration. If migrations prevent downgrade, restore matching snapshots to fresh claims, verify ownership and content, then release one writer per claim.
