# Bazarr

Purpose: Bazarr manages subtitles for the media library.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

Shares the media claim with other media apps and uses an appdata claim for its own state.

## Data and recovery

The `bazarr` PVC holds `/config`. [Velero coverage](../backup-system/velero.md#data-and-recovery). The shared media claim is outside that restore set.

## Networking and monitoring

The [app values](../../../../apps/media/bazarr/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

The shared claim ownership rule applies even when only subtitles are changed.

## Sources

- [App metadata](../../../../apps/media/bazarr/app.yaml)
- [Helm values](../../../../apps/media/bazarr/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
- [Shared media group](../../decisions/shared-media-group.md)
