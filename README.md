# Home Ops

A single-node Talos Linux homelab managed by Argo CD. OpenEBS provisions application volumes on ZFS. Velero protects Kubernetes application volumes and Kopia backs up workstation Documents. The local ZFS-backed S3 store mirrors both to Backblaze B2. Separate ZFS datasets hold the files shared over SMB. Ansible bootstraps the node and platform, and OpenTofu manages external infrastructure.

The [knowledge wiki](docs/wiki/index.md) covers the architecture, applications and operating procedures.

## Install or recover the cluster

Set up the [operator tools](docs/wiki/agent-workflow.md#local-setup) and [1Password CLI access](docs/wiki/operations/secrets-maintenance.md#setup-without-cluster-access). Identify the [system SSD, uplink](docs/wiki/architecture/talos-bootstrap.md#identify-the-node) and [storage pool](docs/wiki/architecture/storage.md#prepare-storage-for-a-talos-install). Choose the procedure that matches the state you have.

| Starting point | Procedure |
| --- | --- |
| First installation with empty appdata | Follow [first boot and pool enrollment](docs/wiki/architecture/talos-bootstrap.md#first-boot-and-pool-enrollment), then the [first-installation handoff](docs/wiki/architecture/gitops-delivery.md#first-installation-and-recovery). |
| Rebuilding with application data to recover | [Bootstrap a fresh control plane and restore the application claims](docs/wiki/operations/velero-recovery.md#bootstrap-a-fresh-control-plane) before releasing GitOps. |
| Rebuilding with a separately saved native etcd snapshot | Follow the [optional Talos etcd recovery procedure](docs/wiki/architecture/talos-bootstrap.md#optional-native-etcd-recovery) to preserve and verify the existing volume bindings. |

## Operate the homelab

- [Restore application volumes and workstation files](docs/wiki/operations/velero-recovery.md)
- [Connect to the dump and media SMB shares](docs/wiki/apps/selfhosted/samba.md#lan-access-and-recovery)
- [Find an application and its configuration](docs/wiki/index.md#applications)

## Contribute

Read [AGENTS.md](AGENTS.md) for the pull request workflow. After installing the [local tools](docs/wiki/agent-workflow.md#local-setup), use these commands to set up the checkout, list tasks and validate a change.

```sh
task deps
task --list
task fmt
task check
```
