# Backup and recovery

Purpose: connect deployed backup resources with the operator restore procedure.
Status: current. Reviewed against: `6b7d5bf2` and this revision.

The original Restic repository stays on the retained `dpool/restic` dataset
and serves the Kubernetes cluster and existing workstation clients. Separate
CronJobs in home-automation, media, platform-system and selfhosted read their concrete appdata
claims and publish namespace snapshots that retain the historical claim paths.
An explicitly approved maintenance job copies the repository to its established
encrypted B2 destination, then applies local retention on its weekly cadence.
Verify independent remote restores as described in the [runbook](../operations/restic-backup-restore.md).

The [control-plane backup](../apps/platform-system/control-plane-backup.md)
adds a daily `control-plane` snapshot containing the etcd snapshot and
its volume inventory. Both files use the shared repository's encryption and
can be recovered with its read credentials and password. Local retention
groups snapshots by host, paths and tags.

The ordinary restore role resolves full snapshot IDs and bound OpenEBS
datasets before stopping consumers. A full restore compares its plan with
current Helm-rendered claim names, namespaces and owners. The runbook also
covers taking a held rollback snapshot after writers stop and before the
first in-place write. The transaction uses per-application Jobs in the
claim's namespace and restores the previous controller and scheduler state
after verified completion. Shared media and repository storage have separate
recovery paths. The [restore decision](../decisions/restic-restore-transaction.md)
records the transaction boundary. A fresh cluster without etcd prepares new OpenEBS claims before Argo starts.
The cold restore verifies the selected snapshot against each empty new
filesystem through the read-only foundation repository. Retained data can
also seed a new claim from a known held snapshot. First handoff verifies
per-claim destination evidence. [Fresh-cluster recovery](../operations/restic-backup-restore.md#new-cluster-or-lost-etcd-state)

Cluster recovery requires human 1Password access to the existing Talos identity
at `op://Homelab/talos_secrets_yaml/value` and the ESO bootstrap token at
`op://Personal/_home-ops-eso/token`. Operator tasks resolve both references at
runtime. Follow the [operator recovery procedure](../operations/secrets-maintenance.md#recover-an-operator-machine)
when setting up a replacement machine.

## Sources

- [Talos identity](../../../ansible/roles/cli_secrets/files/talos.env) and [platform token](../../../ansible/roles/cli_secrets/files/platform.env)
- [Restic values](../../../apps/selfhosted/restic/values.yaml)
- [Restore planning tasks](../../../ansible/roles/restic/tasks/plan.yml)
- [Fresh-claim recovery](../../../ansible/roles/restic/tasks/cold.yml)
- [Restore entry point](../../../ansible/roles/restic/tasks/main.yml)
- [Restore execution tasks](../../../ansible/roles/restic/tasks/execute.yml)
- [Restore Taskfile entry points](../../../Taskfile.yaml)

## Related pages

- [Storage](storage.md)
- [Restic runbook](../operations/restic-backup-restore.md)
- [Talos bootstrap](talos-bootstrap.md)
