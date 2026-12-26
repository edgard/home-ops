# Proposal

## Why

An always-on workstation would let a personal assistant use a browser and Linux applications, run development tools and keep working when the operator closes a laptop. The existing Talos SSD can serve the OS and build caches. A separate ZFS disk gives large checkouts room to grow without consuming the space Talos needs for node operations.

## What Changes

- Run one Debian 13 amd64 workstation under KubeVirt on the existing single node. Keep the physical disk layout intact. Give Debian a 128 GiB SSD system disk and a 512 GiB projects disk on the existing ZFS HDD pool.
- Manage the virtualization platform and VM through Argo CD. Use Ansible for admission of both retained volumes, first boot and repeatable guest setup.
- Run Hermes natively with Agent Screen, persistent Chromium, desktop applications and a shared project workspace. Provide private access from desktop and mobile clients and SSH access to the same checkout.
- Give Hermes and Codex CLI independent interactive ChatGPT sign-ins. Support delegated work in separate Git worktrees and local builds with Docker.
- Back up selected SSD state through Kopia, the ZFS backup store and its B2 mirror. Exclude the entire projects disk. Re-clone from Git after its loss. Local-only work can be lost. Monitor both disks and retain them on rollback.

## Capabilities

### New Capabilities

- `hermes-workstation` covers the private desktop, development environment, sign-ins, lifecycle and recovery of the guest.

### Modified Capabilities

- `platform-recovery` recognizes the exact SSD and ZFS workstation claims as separately recovered storage and guards boot, reattachment and teardown.
- `repository-validation` keeps application discovery consistent as the operator and workstation join the existing inventory.

## Impact

Implementation would touch Talos volume configuration, a dedicated ZFS dataset, Argo projects and apps, KubeVirt APIs, Ansible, backup checks, monitoring, validation and the wiki. This proposal changes planning files only. It leaves the current assistant in service. Importing its history, adding T3, local inference, public endpoints, rebuilding the node and migrating existing checkouts are outside the change.
