# Tasks

These are future implementation tasks. Use reviewed PRs. In each PR update affected wiki pages, index, sources and log, run `task fmt`, `task check` and strict OpenSpec validation and inspect the diff and ignored files. Keep scratch work outside the checkout. Wiki paths below are relative to `docs/wiki/`.

## 1. Storage and recovery safeguards

- [x] 1.1 Refresh physical identities, SSD and ZFS capacity, Tuppr targets, KVM, TUN, vhost-net and scheduling headroom. Record a go/no-go budget including outstanding allocations, peak scratch, launcher overhead and 30% SSD reserve.
- [x] 1.2 Recognize only the two approved static claims. Test absent, pending, retained and wrong namespace, class, capacity, path or UID cases. Verify existing static bindings, managed claims and both Velero selections stay intact.
- [x] 1.3 Separate cold recovery from workstation admission. Test discovery before KubeVirt installation, API failure, active writers, overlapping mounts and lock loss. Reject an unreserved PV even with no claim. For existing bindings require a verified Halted state and explicit admission before guest startup during cold recovery. Confirm ordinary reconciliation is unchanged. Verify teardown and reset refuse retained or unknown storage using offline cases.
- [x] 1.4 Update `architecture/storage.md`, `architecture/talos-bootstrap.md` and `operations/velero-recovery.md`. Run platform recovery and wiki checks.

## 2. KubeVirt and storage preparation

- [x] 2.1 Add the KubeVirt namespace, project, pinned operator and CR. Check provenance, namespace and CRD ownership, Helm and flat manifest renders and application discovery.
- [x] 2.2 Verify the release, VM schemas and Kubernetes targets together in the existing validation gate. Exercise a partial upgrade, unsupported target, missing schema and invalid VM. Keep controller-owned schemas out of deployment.
- [x] 2.3 Update `architecture/gitops-delivery.md`, `architecture/validation.md`, `apps/platform-system/tuppr.md` and `apps/kubevirt/kubevirt.md`. Check alert inventory and wiki coverage. After sync verify APIs, webhooks, allocatable devices and a hardware-accelerated disposable boot.
- [x] 2.4 Add targeted Ansible steps for the Talos directory and dedicated ZFS dataset. Check the no-reboot dry run, unchanged boot ID, disk layout, pool identity, dataset GUID and exact mounts. Verify projects stay outside appdata snapshots, shares and the backup store.
- [x] 2.5 Prepare or reattach each disk independently under the storage lock. Test the checksum-pinned Debian image, one-time ext4 setup, size, UID 107, identity, atomic publication and claim binding. Rehearse low space, interruption after rename and ambiguous PV creation without replacing data.
- [x] 2.6 On disposable bound claims test manual and automatic starts with a missing, truncated, swapped or incorrectly mounted image. Prove refusal before any write, then verify both valid disks start and stop. Remove only the test resources. Do not admit real disks until this passes.

## 3. Manual pilot

- [x] 3.1 Add the workstations project, namespace, Halted VM, two claims and internal SSH Service. Verify 8 shared vCPUs, 16 GiB guest RAM, distinct disk serials, SSD boot order and shutdown grace. Check both claims wait without PVs and no image appears on sync.
- [x] 3.2 Extend `terraform/tailscale.tf` for the operator's clients on TCP 22 and 443. Review the plan for unchanged router and DNS access. Update `apps/workstations/hermes.md`, `architecture/networking.md` and `architecture/terraform.md`. Verify application, alert and wiki coverage.
- [x] 3.3 Admit both disks with the VM Halted, then reconcile Manual and start once. Verify cloud-init, console SSH identity, grown root filesystem, 128 GiB SSD backing and 512 GiB ZFS backing. Test missing and wrong `/srv/projects` mounts without writes to the SSD.
- [x] 3.4 Provision accounts, patches, guest agent, SSH and Tailscale. Verify Ansible convergence, private reconnect, denied unauthorized clients and actual guest network reach. Confirm no public route or cluster credentials.
- [x] 3.5 Install pinned native Hermes, Agent Screen, local Chromium, LibreOffice, Codex CLI, development tools and rootless Docker with Compose. Check service and SSH environments, daemon startup without a desktop login and no administrator access for daily work.
- [x] 3.6 Disable login borrowing and paid fallbacks before setup. Complete separate interactive ChatGPT sign-ins and configure the private Webapp. Verify independent status after restart, unauthorized Webapp denial and failure handling without charges or token disclosure.
- [x] 3.7 Test one Mac and phone conversation, client disconnect during a job, browser takeover and handback, persistent test cookie after restart and a saved graphical document edit. Confirm the operator can reconnect and see the result.
- [x] 3.8 Delegate from the gateway with workspace-write. Check two HDD worktrees, sandbox failure handling, a local Compose test in Chromium and the same diff over Mac SSH. Measure clone, status and build latency on a representative repository. Remove the pilot stack.
- [x] 3.9 Document setup, sign-in recovery, checkout sharing and upgrade procedures in `apps/workstations/hermes.md` and `architecture/secrets.md`. Verify the instructions under the service account.
- [x] 3.10 Publish `https://hermes.edgard.org` through the private Gateway. Update `apps/workstations/hermes.md`, `architecture/networking.md` and `architecture/secrets.md`. Verify private DNS, TLS, the Nous callback and anonymous denial, preserve SSH and loopback health, retire the old Serve mapping and resume capture after the VM restart.

## 4. SSD backup and commissioning

- [x] 4.1 Create the bounded daily SSD export. Verify consistent Hermes data and a saved document. Use test credentials, a browser session and a link to a unique file on `/srv/projects`. Verify the published archive excludes them and rejects partial input.
- [x] 4.2 Configure restricted read-only SFTP and a non-overlapping backup-checks job. Test host key pinning, denied writes and shell access, bounded staging and credential separation. Verify the exact Kopia source and digest from a fresh snapshot. Reject stale, duplicate and interrupted transfers.
- [x] 4.3 Test an older pending mirror freeze and restore the exact generation from B2 to a small isolated fixture. Check the local snapshot and B2 copy for the saved document and all exclusions from 4.1. Verify conversation, memory, skill, settings and paused schedule. Confirm Hermes, Codex CLI and the browser require fresh sign-in.
- [x] 4.4 Monitor both filesystems, SSD reserve, pool health, gateway and the dedicated capture job. Simulate a hold longer than two days, an unplanned outage, missing metrics and a restart with only a stale capture. Verify other workstation checks and B2 stay active and only a fresh post-restart capture restores backup health. Use matching-version MetricsQL tests and live observations. Verify `task generate:check`.
- [x] 4.5 Update `architecture/backup-recovery.md`, `architecture/uptime.md`, `apps/backup-system/backup-checks.md`, `apps/backup-system/backup-store.md`, `apps/backup-system/velero.md`, `apps/platform-system/grafana.md`, `operations/velero-recovery.md` and `operations/secrets-maintenance.md` where affected. Run backup, credential and wiki checks.
- [x] 4.6 Rehearse cold sync in either app order and recovery with a retained OS. Verify disabled services before isolated boot, no duplicate work, restored SSH trust and a fresh capture. Test each disk loss independently using disposable media. Verify the replacement mount UUID and re-clone a sample repository after projects loss.
- [x] 4.7 Rehearse rollback. Drain work, stop guest automation while reachable, verify a final SSD snapshot, reconcile Halted and confirm zero launchers, two retained disks and unaffected coverage. Check the unreachable-guest procedure.
- [x] 4.8 Only after pilot acceptance switch to Always in Git. Verify one returning gateway, projects, browser profile and schedules after restart. Keep Dot available.

## Workflow follow-up

- At the next planned node maintenance event verify unattended recovery. On the next KubeVirt upgrade confirm the running launcher uses the new release.
