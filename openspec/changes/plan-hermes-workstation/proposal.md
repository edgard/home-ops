# Proposal

## Why

An always-on workstation would let a personal assistant use a browser and Linux applications, run development tools and keep working when the operator closes a laptop. The existing Talos SSD can provide responsive local storage if the deployment accounts for shared space, loss of the system disk and unattended node upgrades.

## What Changes

- Run one Debian 13 amd64 workstation under KubeVirt on the existing single node. Keep the system disk layout intact and use a bounded virtual disk on the SSD.
- Manage the virtualization platform and VM through Argo CD. Use Ansible for storage admission, first boot and repeatable guest setup.
- Run Hermes natively with Agent Screen, persistent Chromium, desktop applications and a shared project workspace. Provide private access from desktop and mobile clients and SSH access to the same checkout.
- Give Hermes and Codex CLI independent interactive ChatGPT sign-ins. Support delegated work in separate Git worktrees and local builds with Docker.
- Protect recoverable guest state through Kopia, the ZFS backup store and its existing B2 mirror. Prove restoration, monitor capacity and availability, and retain the disk on rollback.

## Capabilities

### New Capabilities

- `hermes-workstation` covers the private desktop, development environment, sign-ins, lifecycle and recovery of the guest.

### Modified Capabilities

- `platform-recovery` recognizes the exact SSD claim as separately recovered storage and guards boot, reattachment and system-disk teardown.
- `repository-validation` keeps application discovery consistent as the operator and workstation join the existing inventory.

## Impact

Implementation would touch Talos volume configuration, Argo projects and apps, KubeVirt APIs, Ansible, backup checks, monitoring, validation and the wiki. This proposal changes planning files only. It leaves the current assistant in service. Importing its history, adding T3, local inference, public endpoints, rebuilding the node and migrating existing checkouts are outside the change.
