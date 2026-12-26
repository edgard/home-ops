# Design

## Context

The [proposal](proposal.md) adds one workstation to the existing single-node cluster. The live preflight found AMD SVM, KVM, TUN and vhost-net on a 24-thread machine with about 63 GiB RAM. It found no KubeVirt installation. The existing SSD's free space is inside the XFS filesystem mounted at `/var`. It shares space and I/O with the control plane, container images and logs. A read-only sample showed about 308 GiB available, down from about 410 GiB in a month. Recheck before provisioning.

[ApplicationSet](../../../argocd/appsets/apps.appset.yaml) children reconcile independently with pruning and self-healing. The [claim inventory](../../../ansible/roles/platform/files/claims.py) admits two named static bindings. [Velero](../../../apps/backup-system/velero/config/policies.yaml) protects managed ZFS volumes. A local VM disk gets neither CSI snapshots nor automatic admission under these rules.

## Goals / Non-Goals

**Goals**

Keep a usable Debian computer running across client disconnects and normal node restarts. Let an operator take over the same browser and edit the same checkout independently of an agent chat. Make loss of the boot SSD recoverable and a failed experiment reversible.

**Non-goals**

No additional hardware, repartitioning, live migration, GPU passthrough, nested hypervisor, macOS builds or cluster migration. No Dot shutdown or history import. Voice parity and extra messaging bridges can be evaluated separately. A restored machine may require new logins. Running processes and unsaved browser tabs are outside recovery.

## Decisions

### 1. One native Debian guest

Start with 8 shared vCPUs, 16 GiB guest RAM, a 128 GiB virtio system disk and remote inference. Account for launcher overhead, request the full guest memory and leave CPU and RAM for the node. Check actual scheduling and build contention before increasing resources. A native guest keeps system packages, systemd services, local Docker and interactive tools together. A pod would need image rebuilds for durable system installs. A separate SSH desktop would leave some browser execution on the gateway.

Use the [Debian 13 generic amd64 cloud image](https://wiki.debian.org/Cloud#FAQ) and the standard kernel. Pin an immutable build and verify Debian's signed checksums before conversion. Use cloud-init for initial identity, a public SSH key and minimum provisioning only. Use idempotent Ansible roles for guest configuration, package updates, QEMU guest agent, tool versions, services and backup setup. Preserve user additions and projects across reruns. Keep base image updates for new builds. Patch existing guests in place.

### 2. Two independently reconciled applications

| Owner | Scope |
| --- | --- |
| Root GitOps | Declare projects and namespaces for `kubevirt` and `workstations`. Keep workloads out of Talos-admin namespaces. |
| `apps/kubevirt/kubevirt` | Own pinned upstream operator resources and one KubeVirt CR. The operator owns generated components and workload CRDs. |
| `apps/workstations/hermes` | Own one VM, its static claim and an internal SSH Service selecting only its launcher. |
| Operator tasks | Verify the physical target, publish the disk and prebound PV, configure Debian, perform enrollment and recovery. |

Keep both app descriptors and nonempty chart renders using the existing app-template chart with empty controllers and [v5 raw resources](https://bjw-s-labs.github.io/helm-charts/docs/app-template/reference/rawresources/) for the CR and VM respectively. Keep the claim in flat YAML where recovery sees it. Import the verified [upstream operator release](https://github.com/kubevirt/kubevirt/releases/tag/v1.10.0) as reviewable manifests with provenance, removing duplicate namespace ownership. Check release compatibility with the actual Tuppr targets on every upgrade. Use single-node replica settings where supported and hardware acceleration only.

Validate the VM against schemas extracted from the same upstream release, even though its CRDs are installed dynamically. Keep schema inputs out of Argo's deployable directory. Reject missing schemas. Use bounded retries and resource-specific dry-run handling for missing CRDs during cold sync. Verify established APIs, webhooks, operator health, allocatable devices and admission before boot. No cross-application wave dependency, dummy chart, global ignore or additional CDI operator. Existing [selection checks](../../../validation/sources.py) and [alert inventory](../../../validation/alert_inventory.py) must see both children.

### 3. Admit the SSD disk once

Add a separate [directory user volume](https://docs.siderolabs.com/talos/v1.15/configure-your-talos-cluster/storage-and-disk-management/disk-management/user) named `hermes` beside `openebs-keys`. Apply only the reviewed new document to the verified live node after a no-reboot dry run. Verify no staging conflict, disk layout change, ZFS policy change or broader mount. Never pass the physical SSD to the guest.

Use one raw [KubeVirt filesystem disk](https://kubevirt.io/user-guide/storage/disks_and_volumes/#persistentvolumeclaim) under `/var/mnt/hermes/root/disk.img`. Talos creates the parent. Only the admission operation publishes the child directory. Set `workstations/hermes-root` to an explicit empty storage class, Filesystem, ReadWriteOnce, volumeName `hermes-root`. Create the local PV outside Argo, with that exact directory, Retain, node affinity to `homelab` and claimRef including the current claim UID. This makes the PV a deliberate release step. A missing PV leaves the claim unbound on a new cluster. A recreated claim cannot take an old disk by name.

- Reuse the [storage lock](../../../ansible/roles/platform/tasks/with_storage_lock.yml) and target checks. Verify node identity, current boot, mount source and actual available bytes. Reject other owners, untrusted overlapping host paths, VM instances, launchers, importer pods or a changing lock. Inspect propagated root mounts including the CSI driver, node exporter, storage maintenance and backup jobs. Verify the exact trusted owner and access or stop conflicting writers before proceeding. Keep the existing cold ZFS fence intact. RWO alone allows concurrent consumers on one node.
- Require explicit fresh or recovery mode. For fresh creation require an empty verified directory. In a bounded, short-lived helper mounting only the dedicated directory, stage a verified raw image, grow it to the target, inspect it and set UID 107. Check capacity for simultaneous source, staging, final file and runtime overhead. Publish by atomic no-replace rename on the same filesystem. Remove the helper by UID and recheck all evidence before publishing the PV. An interrupted or unidentified image requires inspection. Never initialize an empty claim on VM start.
- For existing storage verify the retained disk's enrollment record, format, size, path, owner, binding and absence of competing writers. Keep disk identity and recovery evidence outside the SSD. Record an immutable installation identifier alongside the disk and match it against the external record on reattachment. Never repurpose a released PV automatically.
- Treat the exact pending pair as optional for the unrelated platform handoff. Extend [storage validation](../../../ansible/roles/platform/filter_plugins/storage.py) for present objects, wrong bindings and writer detection. Exclude only the confirmed static disk from managed claim creation. The new namespace is outside both Velero schedules. Preserve both existing static checks and every managed PVC check.

The directory has no quota. Enforce the virtual size, budget the full 128 GiB even for sparse allocation and require at least 30% of host filesystem capacity free after worst-case allocation and scratch use. A full guest would leave about 180 GiB at the sampled usage before temporary costs. Monitor host free space and latency, guest capacity, Docker growth and disk pressure. Refuse expansion below the reserve. Never delete user data to make room.

### 4. Private clients and independent logins

Use pod networking with [masquerade](https://kubevirt.io/user-guide/network/interfaces_and_networks/) and explicit SSH forwarding. Bootstrap via operator port-forward and check the guest's SSH host key against its console. Join the guest as a designated Tailscale device. Extend [tailnet policy](../../../terraform/tailscale.tf) only for the operator's clients to that device on TCP 22 and 443. Preserve router grants and routes. Use ordinary SSH keys for the shell. No LAN bridge, public DNS entry, Funnel, exposed VNC, browser debugging port or host container socket.

Run one gateway as a dedicated login user with systemd enabled at boot and linger if required. Bind the Webapp to loopback. Use [Tailscale Serve and Webapp authentication](https://hermesagent.com/docs/user-guide/mobile) with the exact private HTTPS origin and operator-only Nous Portal OAuth for client access. Keep this identity separate from inference. Verify that a second identity is rejected. Test Desktop, browser and mobile against the same gateway. Use SSH to inspect or repair it if Webapp authentication is unavailable.

Before either model login, set [Hermes credential adoption](https://hermesagent.com/docs/user-guide/security#borrowed-cli-logins-codex-cli-claude-code) off with `auth.adopt_external_logins: false`. Use a fresh [Hermes ChatGPT login](https://hermesagent.com/docs/integrations/providers) for `openai-codex`, decline CLI import, then perform [Codex CLI device login](https://learn.chatgpt.com/docs/auth#login-on-headless-devices) separately under the runtime user. If device codes are disabled, use each documented browser flow through a temporary loopback SSH tunnel in sequence. Check eligibility, refresh and reauthentication separately. Independent tokens can still share plan limits. Disable billed fallback providers and never copy or log credentials, device codes or refresh tokens. Keep provider approval interactive and out of Git, CI, user-data and deployment output.

### 5. Desktop and development

Use the native Hermes installer with a reviewed version, local terminal backend, [Agent Screen](https://hermesagent.com/docs/user-guide/features/bot-screen), Xfce, TigerVNC, Computer Use and headed Chromium. Start the display on demand, disable its idle stop for long tasks and keep one dedicated persistent profile. Verify the same browser on takeover and handback. Separate profile persistence from live-window lifetime. Install LibreOffice for local document tasks. Use an unprivileged daily user and a separate administrator for provisioning.

Provide SSH, Git, GitHub CLI, Codex CLI, OpenSpec, Task, mise, Rust, Python, Node.js, Go, Docker Engine and Compose inside Debian. Scope Git credentials to enrolled repositories. Treat Docker access as guest administration. Use a stable projects directory and [one worktree per independent task](https://hermesagent.com/docs/user-guide/git-worktrees). Test the [Codex skill](https://hermesagent.com/docs/user-guide/skills/bundled/autonomous-ai-agents/autonomous-ai-agents-codex) from the actual gateway service with workspace-write and approvals intact. Open the same worktree over [remote SSH](https://learn.chatgpt.com/docs/remote-connections) on the Mac. Sharing files does not guarantee a shared CLI conversation. Keep external writes subject to project and operator approval.

### 6. Guest export and off-machine recovery

Use a daily guest export and a trusted Kopia client in `backup-system`. This avoids placing the shared workstation repository password inside an agent-controlled machine or changing the five-repository [mirror enrollment](../../../apps/backup-system/backup-store/scripts/identity.sh). A live copy of the raw VM disk would give weak application consistency and large backups.

1. A persistent guest timer produces a private, versioned export. Use [Hermes backup](https://hermesagent.com/docs/reference/cli-commands#hermes-backup) with paused routines and SQLite-aware capture. Stage privately, require zero exit and integrity checks, and publish only allowlisted restorable contents. Omit login databases, tokens, browser cookies, SSH keys, environment secrets and deployment credentials. Include sanitized configuration, skills, memories, conversations, schedules, user documents, Git metadata, unpushed work, worktrees and selected app state. Preserve relative paths, modes and safe symlinks. Keep package caches, images and build products rebuildable. Include project data volumes only through explicit consistent exports.
2. Publish a complete generation with timestamps, manifest and checksums atomically. Reject partial or changing inputs and bound staging space. A dedicated SSH key can only read completed exports via restricted SFTP. A non-overlapping backup-checks CronJob pulls one fresh generation over the internal Service with a pinned host key. Keep the scoped transfer key in the workload secret workflow. Isolate the pull step from repository credentials. Cap staging, logs and cache within the SSD reserve and check available space per run. Mount verified payloads read-only in Kopia, separate from its writable config and cache. Discard staging afterwards. Never treat a repeated stale export as fresh.
3. Reuse the existing `workstations/` repository and maintenance owner. Use a separate snapshot mode, independent of the existing maintenance script's forced identity. Finish before the 06:00 Warsaw mirror and monitor the capture job alongside coverage. Give the backup job the stable source `documents@hermes:/work/export` and enroll that exact identity in the private [coverage roster](../../../docs/wiki/apps/backup-system/backup-checks.md) after the first complete snapshot. Verify the nightly B2 receipt and restore an actual generation independently. Other clients with full workstation repository access can read or remove snapshots. Inspect dotfiles, Git remotes and local configuration for embedded credentials before export and reject unsafe entries. The proposed recovery point is the last verified daily export. A mirror delay extends offsite lag.
4. Restore to a clean guest with schedules and outbound actions disabled. Check one known conversation, memory, document, branch and uncommitted file. Verify Git worktree links. Re-enroll devices and credentials before re-enabling one gateway and its schedules. Do not promise restoration of browser sessions after disk loss.

## Risks / Trade-offs

- **Single-node interruption** → [Tuppr](../../../docs/wiki/apps/platform-system/tuppr.md) may reboot without draining. Test clean guest shutdown and crash recovery separately. Use a guest agent, shutdown grace period and local filesystem checks. No live-migration eviction policy.
- **Shared SSD pressure** → Alert before the reserve is exhausted and suspend heavy builds on sustained contention. Use measured host and guest usage for resizing.
- **Misleading health** → Check guest reachability, a fresh gateway health result, browser and coding smoke tests, backup freshness and absent metrics independently of Argo sync. Report planned stops distinctly.
- **Credential or session failure** → Surface the affected login and pause the affected action. Do not relax sandboxing, borrow another login or silently change billing.

## Migration Plan

1. Merge supporting validation and recovery guards first. Provision the Talos directory and KubeVirt control plane, verify support and establish the private access rules. Keep the current assistant available.
2. Add the guest [halted](https://kubevirt.io/user-guide/compute/run_strategies/). Verify the pending claim, seed and bind once, then pilot with Manual start. Make readiness, backup and restore checks prerequisites to switching Git to Always. On a cold site with Always already in Git, withhold the PV. Reconcile a reviewed Git change to Halted and wait for any pending instance to disappear before disk admission. Switch Git to Manual to start the recovery guest. Withhold routines and normal client access until recovery succeeds. Argo self-healing can undo a live patch.
3. Rehearse a restart, restore and interrupted enrollment before relying on the machine. Recheck coverage after the first offsite cycle. Any decision to retire the existing assistant is separate.
4. To roll back, pause new work, drain tasks and verify a final export and snapshot while the guest is reachable. If unreachable, preserve the disk and record the most recent recovery point. Change Git to Halted, verify the guest and launcher have stopped and retain the disk and claim. Disable access, timers and alerts in order, preserving other coverage. Revert guest changes or roll forward to compatible operator versions. Remove the operator only after all VMs and dependent resources are retired. Never prune the disk, wipe the SSD, reset the node or purge backups as part of rollback.

## Pilot scope

Use a disposable repository, sample documents and LibreOffice. Enroll real projects and additional apps individually after the pilot.
