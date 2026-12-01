# Prowlarr

Purpose: Prowlarr manages indexer integration for the media stack.
Status: current. Reviewed against: `2b1488a25dc2af9e6c4d35c0960cba3306b6ec7b`.

## Dependencies

It uses appdata storage and a Gateway route; other media services consume its configuration.

## Data and recovery

The values declare app-owned PVC (`data`). Check [restore eligibility](../../architecture/backup-recovery.md) against the current claim and storage class.

## Networking and monitoring

The [app values](../../../../apps/media/prowlarr/values.yaml) define the route hostname. The [shared frontend values](../../../../apps/frontend-values.yaml) select the Gateway listener and enable uptime probes. App values can override the probe URL.

## Operational note

Changes to indexer wiring should be verified with the consuming services.

## Sources

- [App metadata](../../../../apps/media/prowlarr/app.yaml)
- [Helm values](../../../../apps/media/prowlarr/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
- [FlareSolverr](../../../../apps/media/flaresolverr/values.yaml)
