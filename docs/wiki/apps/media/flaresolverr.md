# FlareSolverr

Purpose: FlareSolverr provides an internal browser-challenge helper for media services.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

It is an internal service without a declared appdata claim or routed endpoint in this app configuration.

## Data and recovery

Browser sessions use container-local storage. This deployment has no PVC to restore.

## Networking and monitoring

Media clients reach the internal ClusterIP Service on port 8191.

## Operational note

Consumers must be checked before changing its service or container behavior.

## Sources

- [App metadata](../../../../apps/media/flaresolverr/app.yaml)
- [Helm values](../../../../apps/media/flaresolverr/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Prowlarr](prowlarr.md)
