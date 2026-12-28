# Source catalog

Purpose: locate the evidence used to build and maintain this wiki.
Status: current. Reviewed against: `f2e6b486` and this revision.

The immutable starting snapshot is Git commit
[`2b1488a2`](https://github.com/edgard/home-ops/tree/2b1488a25dc2af9e6c4d35c0960cba3306b6ec7b).
Current claims link to the owning files on the active branch; historical reasons
link to merged PRs or commits. Git history is the raw source archive. This
catalog is a guide to it, not a copy of all tracked files.

## Current source areas

| Area | Primary source | Wiki synthesis |
| --- | --- | --- |
| App discovery and reconciliation | [ApplicationSet](../../argocd/appsets/apps.appset.yaml) | [GitOps delivery](architecture/gitops-delivery.md) |
| App definitions | [Apps](../../apps) | [App catalog](index.md#applications) |
| Virtualization | [KubeVirt operator](../../apps/kubevirt/kubevirt), [release validation](../../validation/kubevirt.py) | [KubeVirt](apps/kubevirt/kubevirt.md) |
| Workstation | [VM](../../apps/workstations/hermes), [disk admission](../../ansible/playbooks/hermes-storage.yml), [guest and DNS](../../ansible/roles/hermes_guest/tasks/main.yml), [export](../../ansible/roles/hermes_backup), [capture verification](../../apps/backup-system/backup-checks/scripts/hermes_capture.py) | [Hermes](apps/workstations/hermes.md), [launch checks](operations/hermes-launch.md) |
| Personal memory | [Hindsight chart and database](../../apps/selfhosted/hindsight) | [Access and recovery](apps/selfhosted/hindsight.md) |
| Monitoring | [Grafana](../../apps/platform-system/grafana), [collector](../../apps/platform-system/victoria-metrics) and [probes](../../apps/platform-system/blackbox-exporter) | [Uptime and cutover](architecture/uptime.md) |
| Kubelet certificate issuance | [Talos rotation](../../ansible/roles/talos/files/controlplane-patch.yaml) and [CSR approval policy](../../apps/kube-system/kubelet-csr-approver/values.yaml) | [CSR approver](apps/kube-system/kubelet-csr-approver.md), [Talos migration](architecture/talos-bootstrap.md#kubelet-serving-certificates) |
| Persistent storage | [OpenEBS and local volumes](../../apps/kube-system/zfs-localpv), [claim inventory](../../ansible/roles/platform/files/claims.py), [storage gates](../../ansible/roles/platform/tasks) | [Storage](architecture/storage.md), [backup and restore](operations/velero-recovery.md) |
| Backup and offsite replication | [Velero, VersityGW and Kopia jobs](../../apps/backup-system), [transfer credential](../../apps/backup-system/backup-checks/manifests/hermes-transfer.externalsecret.yaml), [mirror scripts](../../apps/backup-system/backup-store/scripts) | [Backup architecture](architecture/backup-recovery.md), [recovery runbook](operations/velero-recovery.md) |
| Bootstrap and operations | [Ansible](../../ansible) and [Taskfile](../../Taskfile.yaml) | [Talos](architecture/talos-bootstrap.md), [recovery](architecture/backup-recovery.md) |
| Secrets and CLI inputs | [CLI scope files](../../ansible/roles/cli_secrets/files), [1Password store](../../apps/platform-system/external-secrets/manifests/onepassword-store.clustersecretstore.yaml), [platform tasks](../../ansible/roles/platform/tasks) | [Secrets](architecture/secrets.md), [maintenance](operations/secrets-maintenance.md) |
| External infrastructure | [Terraform](../../terraform) and [provider lock](../../terraform/.terraform.lock.hcl) | [Terraform](architecture/terraform.md) |
| Enforced contracts | [Test guide](../../validation/README.md), [Python metadata](../../pyproject.toml), [Python lock](../../uv.lock), [native adapters and safety checks](../../validation), and [CI](../../.github/workflows/ci.yml) | [Validation](architecture/validation.md) |
| Private repositories and CI | [Forgejo](../../apps/selfhosted/forgejo), [runner](../../apps/selfhosted/forgejo-runner) and [Gateway](../../apps/platform-system/envoy-gateway/manifests/envoy-gateway.gateway.yaml) | [Enrollment](apps/selfhosted/forgejo.md), [workflow compatibility](apps/selfhosted/forgejo-runner.md), [recovery](operations/velero-recovery.md#recover-forgejo) |
| Dependency maintenance | [Renovate configuration](../../.renovaterc.json5) and [CronJob configuration](../../apps/selfhosted/renovate-operator/values.yaml) | [Renovate](apps/selfhosted/renovate-operator.md), [Talos installer](decisions/talos-image-factory.md) |
| Planning records | [OpenSpec configuration](../../openspec/config.yaml) and [change proposals, including archived ones](../../openspec/changes) | [Agent workflow](agent-workflow.md#openspec) |

## Decision evidence

- [Focused CI jobs, PR #258](https://github.com/edgard/home-ops/pull/258)
- [Gluetun health incident, PR #383](https://github.com/edgard/home-ops/pull/383)
- [Authenticated CrossWatch route, PR #387](https://github.com/edgard/home-ops/pull/387)
- [Talos Image Factory installer, PR #394](https://github.com/edgard/home-ops/pull/394)
- [Gatus deployment, PR #397](https://github.com/edgard/home-ops/pull/397),
  [retirement of the old stack, PR #398](https://github.com/edgard/home-ops/pull/398), and
  [grouped checks, PR #399](https://github.com/edgard/home-ops/pull/399)
- [Shared media ownership, PR #406](https://github.com/edgard/home-ops/pull/406)
- [Validation structure, PR #409](https://github.com/edgard/home-ops/pull/409)
- [Jellyfin staging, PR #411](https://github.com/edgard/home-ops/pull/411),
  [health probes, PR #412](https://github.com/edgard/home-ops/pull/412),
  [Plex removal, PR #413](https://github.com/edgard/home-ops/pull/413), and
  [LAN discovery, PR #414](https://github.com/edgard/home-ops/pull/414)
- [Telemetry storage, PR #521](https://github.com/edgard/home-ops/pull/521)
- [Envoy Gateway ingress cutover, PR #534](https://github.com/edgard/home-ops/pull/534)
- [Tuppr upgrade automation, PR #537](https://github.com/edgard/home-ops/pull/537)
- [1Password secret migration, PR #569](https://github.com/edgard/home-ops/pull/569)
- [Restic retirement, PR #574](https://github.com/edgard/home-ops/pull/574)
- [Grafana Linear delivery, PR #604](https://github.com/edgard/home-ops/pull/604),
  [incident closure, PR #606](https://github.com/edgard/home-ops/pull/606), and
  [Slack retirement, PR #609](https://github.com/edgard/home-ops/pull/609)

These PRs explain the current design. Retired components and routine version
updates are not treated as current architecture. External upstream docs may be
linked from an affected page with a short relevance note; they are not copied.

## Related pages

- [Index](index.md)
- [Wiki maintenance rules](AGENTS.md)
