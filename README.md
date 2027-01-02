# Home Ops

This repository contains the configuration and runbooks for a single-node Kubernetes homelab running Talos Linux.

The [knowledge wiki](docs/wiki/index.md) covers the architecture, applications and operating procedures.

## Install or recover the cluster

Set up the [operator tools](docs/wiki/agent-workflow.md#local-setup) and [1Password CLI access](docs/wiki/operations/secrets-maintenance.md#setup-without-cluster-access). Identify the [system SSD, uplink](docs/wiki/architecture/talos-bootstrap.md#identify-the-node) and [storage pool](docs/wiki/architecture/storage.md#prepare-storage-for-a-talos-install). Choose the procedure that matches the state you have.

| Starting point | Procedure |
| --- | --- |
| First installation with empty appdata | Follow [first boot and pool enrollment](docs/wiki/architecture/talos-bootstrap.md#first-boot-and-pool-enrollment), then the [first-installation handoff](docs/wiki/architecture/gitops-delivery.md#first-installation-and-recovery). |
| Rebuilding with application data to recover | [Bootstrap a fresh control plane and restore the application claims](docs/wiki/operations/velero-recovery.md#bootstrap-a-fresh-control-plane) before releasing GitOps. |

## Operate the homelab

- [Restore application volumes and workstation files](docs/wiki/operations/velero-recovery.md)
- [Connect to the dump and media SMB shares](docs/wiki/apps/selfhosted/samba.md#lan-access-and-recovery)
- [Find an application and its configuration](docs/wiki/index.md#applications)

## Contribute

Follow the [shared contribution guide](https://github.com/edgard/.github/blob/master/CONTRIBUTING.md) and [security policy](https://github.com/edgard/.github/blob/master/SECURITY.md).
[Report a vulnerability privately](https://github.com/edgard/home-ops/security/advisories/new).
Use a minimal configuration with placeholder values. Remove credentials,
private hostnames, network details and personal data. Keep state files, plans,
kubeconfigs and raw cluster logs out of the report.

Start with the [repository rules](AGENTS.md). Name the affected workload,
manifest or OpenTofu resource and describe deployment, verification and recovery.
Argo CD may apply merged changes automatically. Follow the
[validation guide](validation/README.md#development-cycle) for temporary files
and permanent tests. Include affected [wiki pages](docs/wiki/AGENTS.md) in the
same PR, list the pages reviewed and run `task test -- validation/test_wiki.py`.

After installing the [local tools](docs/wiki/agent-workflow.md#local-setup), use these commands to set up the checkout, list tasks and validate a change.

```sh
task deps
task --list
task fmt
task check
```
