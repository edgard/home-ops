# Bambuddy

Purpose: Bambuddy manages 3D-printer related application data.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

It uses an appdata claim and a temporary log volume behind the shared Gateway.

## Data and recovery

The `bambuddy` PVC holds `/app/data`. [Velero coverage](../backup-system/velero.md#data-and-recovery).

## Networking and monitoring

The [app values](../../../../apps/selfhosted/bambuddy/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

Temporary logs and persistent application data have different recovery behavior.

## Sources

- [App metadata](../../../../apps/selfhosted/bambuddy/app.yaml)
- [Helm values](../../../../apps/selfhosted/bambuddy/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
