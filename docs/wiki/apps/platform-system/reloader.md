# Reloader

Purpose: Reloader restarts workloads when referenced configuration changes.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

Controllers in other apps opt in through annotations.

## Data and recovery

Reloader watches configuration in Kubernetes and has no appdata claim.

## Networking and monitoring

The controller watches the Kubernetes API for changes to Secrets and ConfigMaps.

## Operational note

A Reloader rollout still needs application-level checks for sensitive or shared-storage changes.

## Sources

- [App metadata](../../../../apps/platform-system/reloader/app.yaml)
- [Helm values](../../../../apps/platform-system/reloader/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Validation](../../architecture/validation.md)
