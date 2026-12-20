# Prowlarr

Purpose: Prowlarr manages indexer integration for the media stack.
Status: current. Reviewed against: `5b437562` and this revision.

## Dependencies

It uses appdata storage and a Gateway route; other media services consume its configuration.

## Data and recovery

The `prowlarr` PVC holds `/config`. [Velero coverage](../backup-system/velero.md#data-and-recovery).

## Networking and monitoring

Follow the [Forms login procedure](../../architecture/networking.md#media-sign-in) before rollout or restore.

The [app values](../../../../apps/media/prowlarr/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

Changes to indexer wiring should be verified with the consuming services.

## Sources

- [App metadata](../../../../apps/media/prowlarr/app.yaml)
- [Helm values](../../../../apps/media/prowlarr/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
- [FlareSolverr](flaresolverr.md)
