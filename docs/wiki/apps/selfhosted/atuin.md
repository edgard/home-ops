# Atuin

Purpose: Atuin provides a private shell-history synchronization service.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

It uses the shared Gateway and an appdata claim.

## Data and recovery

The `atuin` PVC holds `/config`. [Velero coverage](../backup-system/velero.md#data-and-recovery).

## Networking and monitoring

The [app values](../../../../apps/selfhosted/atuin/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

Stateful history belongs to the appdata recovery path; inspect current claim eligibility before restore.

## Sources

- [App metadata](../../../../apps/selfhosted/atuin/app.yaml)
- [Helm values](../../../../apps/selfhosted/atuin/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
