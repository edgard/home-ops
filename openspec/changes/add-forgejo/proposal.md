# Proposal

## Why

Personal repositories need a private Git home that can run existing Linux workflows with few edits. Those workflows build and run containers, so a working Docker engine and Buildx are part of the first release.

## What Changes

- Host Forgejo at `git.edgard.org` on the existing Talos cluster. Support the web UI, Git over HTTPS and key-based Git over SSH from the LAN and authorized Tailscale clients. Require sign-in, close registration and default repositories to private.
- Store repositories, database and associated files together on managed ZFS storage. Preserve the claim during GitOps maintenance. Verify restored data and keys before startup, rehearse recovery offline and monitor the service.
- Keep the existing Renovate policy. Use scheduled backups for routine updates, verify a stopped-server backup before major upgrades and prevent incompatible schema downgrades.
- Run Forgejo Actions entirely in Kubernetes. Give trusted personal workflows a separate Forgejo Runner with a privileged Docker-in-Docker sidecar and Ubuntu job images. Run one job at a time and require automatic cleanup before the next job can start. Reconcile runner credentials after database recovery before reopening access. Test Docker builds, Buildx, service containers and access to private images.
- Measure compatibility with representative GitHub Actions workflows, including a reusable workflow with inputs and outputs and a job that probes a container on a published loopback port. Document necessary edits for GitHub-hosted runner checks. Keep the GitOps source and current GitHub workflows in place.

## Capabilities

### New Capabilities

- `forgejo` covers private repository access, durable storage, monitoring and recovery.
- `forgejo-actions` covers workflow discovery, trusted execution, Docker access and compatibility checks.

### Modified Capabilities

None. The existing credential, recovery, monitoring and validation requirements apply to the new applications.

## Impact

Implementation would add two Argo CD applications, Forgejo credentials, an appdata claim, private SSH routing, a scoped Tailscale rule and operating guidance. The privileged sidecar increases the impact of running untrusted code on the single node. Repository migrations, public access, virtual machines, additional hardware and changes to other repositories are outside this change.
