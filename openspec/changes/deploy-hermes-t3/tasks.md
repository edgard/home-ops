# Tasks

Use disposable data and test identities for preflight checks. Reserve production enrollment and live acceptance for the authorized rollout in section 7.

## 1. Verify the runtimes on Talos

- [x] 1.1 Pin the Hermes desktop image and test its stock entrypoint with disposable data. Verify the gateway runs unprivileged, the Webapp serves HTTP and WebSockets, and Agent Screen opens Chromium without exposing VNC or debugging ports.
- [x] 1.2 Package the complete checksum-verified T3 Linux release and pinned development tools in a versioned image. Verify the client loads, the non-root server handles termination, the expected tool versions run and startup logs contain no pairing credentials or QR codes.
- [x] 1.3 Exercise the Codex sandbox with the intended pod security settings and a disposable repository. Verify an allowed command works, an unauthorized write outside the worktree fails and neither workload needs privileged mode, a host mount or a runtime socket.

## 2. Establish private connectivity

- [x] 2.1 Install both pods' network restrictions before starting the applications. Test startup failure on a broken rule, permitted DNS and public traffic, and denied connections to unrelated private services, the shared Gateway, node, metadata and Kubernetes API over the enabled address families. Verify running containers lack network administration capabilities and service-account tokens.
- [ ] 2.2 Route both private hostnames through Envoy. Verify TLS, the original host and scheme, WebSocket upgrades and rejection of unauthenticated access from LAN and Tailscale clients. Check that neither route requires public ingress.
- [ ] 2.3 Configure a private issuer in `selfhosted`, the T3 TLS listener and Hermes-only hostname resolution. Verify the same HTTPS origin on both paths through OAuth discovery, token exchange and MCP. Exercise certificate renewal, CA rotation and Service replacement. Verify only the public CA certificate reaches Hermes.
- [x] 2.4 Review `docs/wiki/architecture/networking.md` and `docs/wiki/architecture/secrets.md`. Document the two traffic paths and credential boundaries in the app pages. Check their descriptions against the rendered mounts, routes and tested access matrix.

## 3. Deliver the remote coding environment

- [x] 3.1 Add `apps/selfhosted/t3` with the pinned image, single Recreate writer, health checks, bounded resources and retained appdata. Render the application and verify stable paths for T3, Codex, checkouts and worktrees, with disposable caches outside the claim.
- [x] 3.2 Configure scoped Git access, private pairing at the HTTPS base URL and Codex CLI ChatGPT sign-in. Verify no Hermes key reaches T3. Test one-use pairing, a revoked client and a missing provider login with disposable state.
- [ ] 3.3 Add `docs/wiki/apps/selfhosted/t3.md` with build, upgrade, pairing, sign-in, project enrollment and recovery steps. Verify a clean build and a direct interactive thread from Desktop with Hermes disconnected. Check that an authorized web client sees the same files.

## 4. Deliver the personal assistant

- [x] 4.1 Add `apps/selfhosted/hermes` with a single Recreate gateway, resource bounds, retained `/opt/data`, headed Chromium and authenticated Webapp. Test empty and populated claims, including session continuity and configuration changes without overwriting memory or the browser profile.
- [ ] 4.2 Configure the dedicated OpenAI API project for main and auxiliary inference. Verify grant eligibility in the linked organization, the owner-selected spending limit, absence of alternate billing credentials and a clear failure on a rejected API call.
- [x] 4.3 Map individual Homelab workload passwords through External Secrets. Verify key delivery and rotation without printing values. Check that stale local settings cannot override new secrets and the owner's personal login stays separate.
- [ ] 4.4 Restrict a dedicated polling Telegram bot to the owner's direct chat. Verify a permitted message is answered with the laptop offline and group, guest and unauthorized messages trigger no tools or pairing codes.
- [ ] 4.5 Add `docs/wiki/apps/selfhosted/hermes.md` with authentication, billing, scheduling and browser handback instructions. Verify the owner can reopen a conversation, take over a test sign-in, return control and disconnect while Hermes continues.

## 5. Connect Hermes to T3

- [ ] 5.1 Configure only the native T3 OAuth MCP connection. Restrict its tools and cap the grant at Supervised. Document environment-wide visibility, the renewal procedure and revocation on both app pages. Verify exposed tools and confirm an approval request waits for the owner.
- [ ] 5.2 Define the Hermes delegation instructions for project selection, Codex, worktree base, request ID, thread link and bounded progress checks. Test an ambiguous project, a lost launch reply and a failed task without creating duplicate work or reporting false success.
- [ ] 5.3 Start Hermes with T3 offline and again with an untrusted certificate. Verify normal chat works and delegation fails safely. Revoke MCP while T3 is running, verify direct clients still work, then reauthorize and read a known thread.

## 6. Prepare GitOps delivery

- [x] 6.1 Register safe uptime probes and run `task generate` and `task generate:check`. Check the expected application and target inventories, review `docs/wiki/architecture/uptime.md` and confirm probes neither invoke a model nor expose private data.
- [x] 6.2 Check the two claims against `docs/wiki/architecture/storage.md`, `docs/wiki/architecture/backup-recovery.md` and `docs/wiki/operations/velero-recovery.md`. Verify each appears once in recovery discovery and both Velero schedules. Document isolated recovery and rollback on each app page.
- [x] 6.3 Check the rendered pod requests and limits against the [design](design.md), accounting for init containers and sidecars. Recheck allocatable capacity and existing requests on Talos before rollout.
- [x] 6.4 Update the wiki index, sources and log as applicable. Run `task test -- validation/test_wiki.py`, `task fmt`, `task check` and `openspec validate deploy-hermes-t3 --strict`. Review the complete diff and ignored files, remove disposable fixtures and record sanitized results and wiki review in the implementation PR.

## 7. Verify the integrated rollout

- [ ] 7.1 After authorized delivery, verify both Argo CD applications track the merged revision, have healthy workloads and pass their private probes. Enroll the owner independently, confirm the live API grant and spending limit, and test a direct coding session and an owner-only Telegram exchange before granting MCP access.
- [ ] 7.2 With the workstation offline, delegate a small task from the owner's phone. Open the returned thread on T3 Desktop, approve a test edit and continue in the same worktree. Verify a separate interactive thread stays independent and the root checkout is untouched. Check API project usage and Codex sign-in separately.
- [ ] 7.3 Compare Hermes typing, scrolling and browser handoff at idle and during a parallel T3 build and test run overlapping an overnight backup. Record peak CPU and memory, throttling, available memory, ARC size and memory stalls. Confirm the desktop stays responsive, existing services and backups stay healthy, and there are no evictions or out-of-memory kills. Reduce build parallelism and retest if responsiveness degrades.
- [ ] 7.4 Replace each pod independently, then verify saved memory, a single scheduled run, browser state, active authorizations, thread identity and uncommitted changes. Inspect interrupted work before retrying.
- [ ] 7.5 Confirm a completed Velero DataUpload for each claim. Restore to isolated fresh claims with outbound actions blocked, verify a known conversation and matching coding worktree, and check the rollback procedure preserves the original claims and prevents competing writers.
