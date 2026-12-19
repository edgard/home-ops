# Sonarr

Purpose: Sonarr manages television acquisition and library state.
Status: current. Reviewed against: `5b437562` and this revision.

## Dependencies

It mounts its appdata claim and the shared media claim and uses the HTTPS Gateway.

## Data and recovery

The `sonarr` PVC holds `/config`. [Velero coverage](../backup-system/velero.md#data-and-recovery). The shared media claim is outside that restore set.

## Networking and monitoring

Follow the [Forms login procedure](../../architecture/networking.md#media-sign-in) before rollout or restore.

The [app values](../../../../apps/media/sonarr/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

Shared media permissions and the qBittorrent/Unpackerr path are cross-service contracts.

## Sources

- [App metadata](../../../../apps/media/sonarr/app.yaml)
- [Helm values](../../../../apps/media/sonarr/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
- [Shared media group](../../decisions/shared-media-group.md)
