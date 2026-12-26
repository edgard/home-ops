# Tasks

These are future implementation tasks. Each rollout phase goes through a branch and reviewed PR. For each PR record the affected wiki review, run `task fmt`, `task check` and strict OpenSpec validation, inspect tracked and ignored files and keep temporary drills outside the checkout. Paths to wiki pages below are relative to `docs/wiki/`.

## 1. Platform prerequisites and GitOps

- [ ] 1.1 Refresh the Talos and Kubernetes targets, KVM, TUN, vhost-net, CPU, RAM and SSD inventory. Match the physical target against the enrolled identity and document a go/no-go result with launcher overhead, simultaneous scratch use and the 30% host reserve.
- [ ] 1.2 Add the isolated Talos directory document and targeted Ansible operation. Review the no-reboot dry run, apply only the intended change during rollout and verify the same boot ID, disk layout, pool policy and correct mount source.
- [ ] 1.3 Add the KubeVirt project, namespace, pinned upstream operator resources and CR. Check release provenance and version support, a single namespace owner, effective Helm and flat manifest renders and absence of duplicate controller-owned CRDs.
- [ ] 1.4 Validate release-matched guest schemas through the existing Kubernetes gate. Exercise a valid VM, an incompatible field and a missing schema without a second chart render. Record the platform risk and validation cost in the PR.
- [ ] 1.5 Update `architecture/gitops-delivery.md`, `architecture/talos-bootstrap.md`, `architecture/validation.md`, `apps/platform-system/tuppr.md` and new `apps/kubevirt/kubevirt.md`. Refresh the index, sources, log and alert inventory. Verify wiki tests, generation drift and all pre-existing children.
- [ ] 1.6 After the operator PR lands, confirm established APIs and webhooks, an available KubeVirt installation, allocatable devices, server-side admission and a disposable hardware-accelerated guest that can stop without migration. Remove pilot resources by identity.

## 2. SSD admission and recovery

- [ ] 2.1 Update claim discovery, storage binding checks and Velero validation for only `workstations/hermes-root`. Exercise absent, approved pending, retained and wrong-class/path/UID cases while preserving existing static and managed coverage.
- [ ] 2.2 Extend the storage lock and writer inventory to VM, launcher, helper and overlapping mount cases. Exercise a lock change, competing consumer and unavailable API. Verify trusted system mounts by exact identity and preserve cold ZFS checks.
- [ ] 2.3 Implement explicit Ansible creation and reattachment operations. Verify the signed Debian 13 generic amd64 build, bounded raw conversion, installation identity, ownership, no-replace publication and final claim UID before creating the retained local PV.
- [ ] 2.4 Rehearse interrupted import, low space, unrecognized files, stale claim and a safe retry on disposable storage. Confirm every refusal preserves existing bytes and no helper or replacement PV remains.
- [ ] 2.5 Protect platform teardown and Talos reset independently of CSI inventory. Verify active, retained and unknown SSD state block destruction using offline cases only. Document recovery and retirement in `architecture/storage.md`, `architecture/talos-bootstrap.md` and `operations/velero-recovery.md`. Run the platform recovery and wiki tests.

## 3. Guest and private access

- [ ] 3.1 Add the workstations namespace and project, halted Hermes VM, static PVC and internal SSH Service. Render 8 vCPU, 16 GiB guest RAM, 128 GiB disk, explicit forwarding and shutdown settings. Verify the claim waits without a PV and no guest or disk appears on sync.
- [ ] 3.2 Extend `terraform/tailscale.tf` only for operator access to the guest. Check the plan preserves all router, DNS and other access rules. Verify authorized and denied paths after enrollment.
- [ ] 3.3 Admit and bind the pilot disk, reconcile Manual in Git and start the VM. Verify physical backing, measured virtual size, SSH host identity from console, successful cloud-init and one running launcher. Confirm no secrets in user-data or logs.
- [ ] 3.4 Provision guest accounts, patching, guest agent, SSH and Tailscale with Ansible. Rerun to prove convergence and persistence of a user-installed tool and local marker. Test SSH from the Mac and private reconnect after reboot.
- [ ] 3.5 Add `apps/workstations/hermes.md` and update `architecture/networking.md`, `architecture/terraform.md`, index, sources, log and alert inventory. Verify both new children exactly once, wiki links, Terraform validation and no new public route.

## 4. Assistant and development workflows

- [ ] 4.1 Install pinned native Hermes and the user service, Agent Screen, Chromium, Computer Use and LibreOffice. Check driver diagnostics, gateway start without desktop login, visible browser, persistent cookie and a saved graphical document edit.
- [ ] 4.2 Serve the loopback Webapp over tailnet HTTPS with operator authentication. Verify desktop and phone conversation continuity, takeover, refusal of agent input during takeover, handback and job completion after client disconnect. Confirm unauthorized access fails.
- [ ] 4.3 Install Codex CLI, Git, GitHub CLI, OpenSpec, Task, mise, language toolchains and guest Docker with Compose. Record version and build smoke checks and prove Docker runs entirely inside the guest.
- [ ] 4.4 Disable login borrowing and paid fallbacks before enrollment. Complete separate interactive ChatGPT flows for Hermes and Codex CLI. Verify independent status after restart and exercise missing-login and exhausted-plan handling without sharing credentials or incurring API charges.
- [ ] 4.5 From the real gateway delegate a disposable coding task to Codex with workspace-write. Verify two worktrees, an unchanged unrelated edit, build and test output, browser inspection of a Compose app and Mac SSH review of the same diff. Remove the pilot stack and scratch data.
- [ ] 4.6 Document enrollments, maintenance, login recovery and the difference between session and checkout sharing in `apps/workstations/hermes.md` and `architecture/secrets.md`. Verify instructions under the service account and run wiki checks.

## 5. Backup and operations

- [ ] 5.1 Implement the bounded guest timer, consistent Hermes export, workspace capture, secret exclusions, manifest and atomic publication. Show a complete export with an uncommitted file. Prove a partial archive, changing tree or credential fixture cannot publish.
- [ ] 5.2 Provision a dedicated read-only transfer identity, pinned guest host key and scoped workload secret. Verify read access to completed exports only, denied writes and shell access, private-key rotation and no repository credentials on the guest.
- [ ] 5.3 Add a non-overlapping backup-checks job with distinct bounded payload, cache and configuration volumes. Verify pull freshness, checksums, read-only capture and the exact Kopia source before the nightly mirror. Exercise replay and transfer failure without replacing a valid snapshot.
- [ ] 5.4 Enroll the successful snapshot in the private roster. Check freshness failure for the missing identity, unchanged repository ownership, unaffected existing sources, an independently verified B2 receipt and a restored offsite sample.
- [ ] 5.5 Monitor host reserve, guest space, service health, coverage and capture job freshness. Verify missing metrics, planned maintenance and recovery with matching-version MetricsQL tests and live observations. Check `task generate:check`.
- [ ] 5.6 Update `architecture/backup-recovery.md`, `apps/backup-system/backup-checks.md`, `apps/backup-system/backup-store.md`, `apps/backup-system/velero.md`, `operations/velero-recovery.md`, `operations/secrets-maintenance.md`, `architecture/uptime.md` and `apps/platform-system/grafana.md` where affected. Run backup, credential and wiki checks and follow the restore instructions against scratch data.

## 6. Commissioning and rollback rehearsal

- [ ] 6.1 Rebuild a disposable guest with routines and external actions disabled. Restore verified data and check a conversation, memory, document, branch, worktree links and dirty file. Confirm credentials require new enrollment and no duplicate job runs.
- [ ] 6.2 Rehearse recovery with an unbound claim and independent app ordering. Verify the rest of the platform can recover, a reviewed Halted state clears pending instances, and only explicit admission permits a start.
- [ ] 6.3 Rehearse rollback by draining work, verifying the final backup, reconciling Halted and checking for zero launchers, a retained disk and unchanged unrelated apps. Exercise reattachment without overwriting the guest.
- [ ] 6.4 After pilot acceptance, move to Always through Git. Check one returning gateway, projects, browser state and scheduled work after a guest restart and the next planned node maintenance event. Record any pending node-level evidence separately. Keep the existing assistant available pending a separate cutover decision.
