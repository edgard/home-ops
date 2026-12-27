# Design

## Context

The [proposal](proposal.md) adds one workstation to the existing single node. A read-only check found AMD SVM, KVM, TUN and vhost-net, 24 CPU threads, about 63 GiB RAM and no KubeVirt. Both storage targets have room at the sampled usage. Recheck before provisioning.

## Goals / Non-Goals

Keep Hermes, a visible browser and a shared development environment available when the laptop disconnects. Keep Dot running during the pilot. Voice, chat history migration from Dot, public endpoints, GPU passthrough, live migration and macOS builds are outside scope.

## Decisions

### One Debian 13 VM

Start with 8 shared vCPUs and 16 GiB guest RAM. Request the guest memory and account for launcher overhead. Use a pinned [Debian 13 generic amd64 cloud image](https://wiki.debian.org/Cloud#FAQ) verified over HTTPS against the official SHA-512 pinned in Git for that dated image. Debian publishes the cloud checksum list without a signature. Bootstrap a public SSH key with cloud-init. Configure the guest agent, accounts, packages and services with idempotent Ansible. Patch in place and preserve user additions.

| Disk | Backing | Contents | Recovery |
| --- | --- | --- | --- |
| 128 GiB root | Talos SSD | Debian, Hermes, browser, documents, tools and bounded build and Docker caches | Rebuild Debian, restore selected state and sign in again |
| 512 GiB projects | HDD pool, dedicated `dpool/hermes-projects` dataset | Git clones and worktrees on ext4 at `/srv/projects` | No backup. Re-clone from Git. Local-only work can be lost. |

Use distinct virtio serials and boot from the SSD. Mount projects by filesystem UUID. Keep the underlying mountpoint unwritable by the daily user and require the expected mount for project work. Never format on boot or silently put checkouts on the SSD.

### Fit the existing GitOps workflow

[ApplicationSet](../../../../argocd/appsets/apps.appset.yaml) children reconcile independently. Declare both projects and namespaces at the root. Use two app-template children with empty controllers and [raw resources](https://bjw-s-labs.github.io/helm-charts/docs/app-template/reference/rawresources/).

- `apps/kubevirt/kubevirt` owns the pinned [upstream operator](https://github.com/kubevirt/kubevirt/releases/tag/v1.10.0) and one KubeVirt CR. Remove duplicate namespace ownership. The operator owns generated components and workload CRDs. Use hardware acceleration and single-node settings. No CDI.
- `apps/workstations/hermes` owns the VM, two flat YAML claims, the internal SSH and Webapp Service selecting the launcher and the private HTTPS route. Use bounded retries and resource-specific dry-run handling for missing CRDs. If retries run out, resync after APIs and webhooks are ready.

Use the existing validation gate to check the operator manifests, version settings and VM schemas as one release against [Kubernetes compatibility](https://kubevirt.io/user-guide/release_notes/) and Tuppr targets. Keep validation-only schemas outside deployed manifests. Reject partial upgrades under the existing review policy.

### Storage admission

Use two [filesystem PVCs](https://kubevirt.io/user-guide/storage/disks_and_volumes/#persistentvolumeclaim) in `workstations`. Both use ReadWriteOnce, explicit empty storage class and a same-named local PV with Retain, node affinity to `homelab` and the current claim UID. Bind each PV to the directory holding its raw `disk.img`. Keep PV creation in Ansible so Git alone cannot release either disk on a fresh cluster.

- `hermes-root` uses `/var/mnt/hermes/root/disk.img` in a Talos [directory user volume](https://docs.siderolabs.com/talos/v1.15/configure-your-talos-cluster/storage-and-disk-management/disk-management/user) alongside `openebs-keys`. Apply only that document after a no-reboot dry run. Preserve the boot disk layout.
- `hermes-projects` uses `/var/mnt/dpool/hermes-projects/volume/disk.img`. Verify pool members, pool and dataset GUIDs and the exact host and kubelet mounts before using the child directory. Keep it outside [hourly appdata snapshots](../../../../docs/wiki/apps/kube-system/storage-maintenance.md), Velero, shares and the backup store. Limit the virtual disk to 512 GiB. Never expose the physical disks.

Extend [claim discovery](../../../../ansible/roles/platform/files/claims.py) and [binding checks](../../../../ansible/roles/platform/filter_plugins/storage.py) only for those two identities. During [cold recovery](../../../../ansible/roles/platform/tasks/start_gitops.yml) preserve the existing writer checks. Successful discovery can show that KubeVirt is not installed yet. Discovery errors still block recovery.

Before first GitOps release, inspect both PV names even if the claims are missing. Block release if a volume could bind without the approved claim UID. For existing bindings require Halted in the verified Git revision and confirm no guest is running or pending. Keep it stopped through explicit admission. Without bindable volumes, absent or expected pending claims allow unrelated recovery. Routine reconciliation continues unchanged.

After handoff, require healthy APIs, reviewed Halted state, no pending instance, no competing writers and the [storage lock](../../../../ansible/roles/platform/tasks/with_storage_lock.yml). Check overlapping mounts and current boot identity. Avoid active Tuppr maintenance. Choose fresh or retained per disk. For a fresh image use a verified empty directory, set UID 107 and publish by atomic no-replace rename. Initialize ext4 once on a new projects image and update the guest mount UUID on replacement. Record disk IDs off-machine. Verify retained images offline. Recheck lock, mounts, revision and claim UIDs before binding. If interrupted, inspect the files and actual bindings before retrying. Never overwrite or adopt uncertain storage.

**Prove restart behavior first.** KubeVirt can create a missing `disk.img` on an already-bound claim. On disposable claims, test a read-only launcher init check using a [scoped Kubernetes policy](https://kubernetes.io/docs/reference/access-authn-authz/mutating-admission-policy/). Require both expected mount sources, image identities, formats and sizes. Verify refusal before any write, including automatic restarts. If the check runs too late or can be bypassed, keep the real VM Halted and revisit disk presentation.

### Private access and sign-in

Use [masquerade](https://kubevirt.io/user-guide/network/interfaces_and_networks/#masquerade) with only SSH and the Webapp forwarded. Bootstrap by port-forward and check the SSH host key via console. Join the guest to Tailscale. Keep the existing [tailnet rules](../../../../terraform/tailscale.tf) for direct operator SSH, the shared Gateway and private DNS. Require SSH keys even inside the cluster. Accept ordinary routed access for browsing and builds. Document reachable LAN and cluster services since outbound traffic uses the pod address. Give the guest no cluster credentials.

Run one gateway as a lingering user service. Use the shared private HTTPS Gateway for both LAN and Tailscale clients. Register only `https://hermes.edgard.org` with [Nous Portal](https://hermesagent.com/docs/user-guide/mobile) and require the registering account. Bind the Webapp to the guest's private masquerade address with its loopback companion for local clients and health checks. Remove the old Tailscale Serve mapping after verification. Use the VM's own name for SSH. No public route, exposed VNC or browser debugging port.

Disable [credential borrowing](https://hermesagent.com/docs/user-guide/security#borrowed-cli-logins-codex-cli-claude-code) with `auth.adopt_external_logins: false` and disable paid fallbacks before setup. Use [Hermes ChatGPT login](https://hermesagent.com/docs/integrations/providers) for `openai-codex`, decline imports, then use [Codex CLI login](https://learn.chatgpt.com/docs/auth#login-on-headless-devices) separately as the same user. Use each tool's supported device or browser flow interactively. Never copy or log credentials. Plan limits may be shared.

### Desktop and coding

Install pinned native Hermes with the local terminal, [Agent Screen](https://hermesagent.com/docs/user-guide/features/bot-screen), Xfce, TigerVNC, Computer Use, headed local Chromium with a persistent profile and LibreOffice. Keep the screen alive for long jobs. Takeover pauses browser and computer-use tools only. Avoid other same-user activity during login. Hand back control and ask Hermes to continue.

Install Git, GitHub CLI, Codex CLI, OpenSpec, Task, mise, Rust, Python, Node.js, Go and [rootless Docker with Compose](https://docs.docker.com/engine/security/rootless/). Use a separate provisioning administrator. Run the user daemon at boot without sudo or a root socket.

Create explicit per-task worktrees outside [Hermes automatic cleanup](https://hermesagent.com/docs/user-guide/git-worktrees). Delegate through the [Codex skill](https://hermesagent.com/docs/user-guide/skills/bundled/autonomous-ai-agents/autonomous-ai-agents-codex) with workspace-write and approvals intact. Stop on sandbox failure. Hermes can run approved Compose tests separately. Review the same checkout over [Mac SSH](https://learn.chatgpt.com/docs/remote-connections). External writes remain subject to approval.

### Back up Hermes and documents only

1. A daily guest timer uses [Hermes backup](https://hermesagent.com/docs/reference/cli-commands#hermes-backup) with paused routines and SQLite-aware capture. Keep the [raw ZIP](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/hermes_cli/backup.py#L179-L189) private. Export only sanitized settings, conversations, memories, skills, schedules and saved documents. Exclude credentials, vault files, browser data, caches and all project files. Never follow links into the projects disk. Publish a checked archive and manifest atomically.
2. A non-overlapping backup-checks job pulls the completed export over restricted read-only SFTP with a pinned host key and scoped workload secret. Isolate transfer credentials from Kopia. Bound temporary storage and mount the verified payload read-only. Keep repository credentials off the VM.
3. Use the existing `workstations/` repository and maintenance owner. Capture as `documents@hermes:/work/export` before the 06:00 Warsaw mirror. Record the generation ID, UTC source time and manifest digest in [snapshot tags](https://kopia.io/docs/reference/command-line/common/snapshot-create/). Reject stale or repeated generations. Verify the archive from its snapshot root before the job reports success.
4. A [mirror retry](../../../../apps/backup-system/backup-store/scripts/snapshot.sh) can publish an older freeze. For the restore drill require a freeze after capture and recover that exact generation from the [receipt-pinned B2 view](../../../../docs/wiki/operations/velero-recovery.md). Report local and offsite freshness separately. Check a known document is present and test credentials, browser state and linked project files are absent at each stage. The clean restore must require fresh logins.

Monitor the dedicated capture job through the existing [backup alert](../../../../apps/platform-system/grafana/alerting/rules.yaml). Keep the shared [workstation roster](../../../../docs/wiki/apps/backup-system/backup-checks.md) unchanged so a long hold cannot make that check fail. On a deliberate maintenance hold, suspend only the Hermes capture job and pause its guest availability alerts. An outage alone never triggers a hold. On return resume monitoring and verify a new post-restart export before reporting healthy. Keep the mirror and other checks running.

## Risks / Trade-offs

- **SSD pressure** → The sampled 308 GiB available minus 128 GiB committed and 139 GiB reserved leaves about 41 GiB for growth and scratch. Budget outstanding sparse allocation and peak scratch without double-counting allocated bytes. Keep 30% free. Use a smaller recovery fixture. Pause heavy builds before exhausting the reserve.
- **HDD latency and capacity** → The pool had 6.03 TiB available. Budget the full 512 GiB plus overhead and other pool growth. Measure real clone, status and build performance before moving real projects.
- **Single-node interruptions** → [Tuppr](../../../../docs/wiki/apps/platform-system/tuppr.md) may reboot without draining. Test crash recovery. For planned [operator upgrades](https://kubevirt.io/user-guide/cluster_admin/updating_and_deletion/) drain work, verify capture, stop cleanly and confirm the new launcher after restart.
- **Confidential data** → Conversation text and documents can contain secrets. Reject detected credentials and treat backups as sensitive. Other clients with full repository access can read or remove snapshots.

## Migration Plan

1. Land recovery guards first. Install the operator and test disposable storage. Reconcile the real VM Halted, bind both volumes and pilot with Manual start. Check desktop, coding, backup and recovery before switching Git to Always.
2. On cold recovery apply the storage checks above. Withhold any new PVs until Git is Halted and pending instances are gone. For a fresh guest restore the SSD export with automation paused, re-enroll logins and verify the SSH pin. Reuse an intact projects disk or start empty and re-clone.
3. A retained OS can start services even in Manual mode. Before boot, disable gateway, timers, Tailscale and Docker offline and disconnect guest networking. Confirm the previous instance is stopped and verify isolation by console. Restore access in stages and confirm one gateway and a new capture before resuming routines.
4. To roll back, drain work and disable automation while reachable. Verify a final SSD export and snapshot or report the last recovery point if unreachable. Set Halted in Git and verify zero launchers. Retain both disks and backups. Suspend the pull job and revoke access. On retirement remove only Hermes monitoring and verify other coverage. Keep the operator until dependent resources are retired.
