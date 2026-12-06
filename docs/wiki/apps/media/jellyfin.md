# Jellyfin

Purpose: Jellyfin serves the media library.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

It uses a configuration claim, temporary cache, read-only shared media, the HTTPS Gateway, and direct LAN networking.

## Data and recovery

The `jellyfin` PVC holds `/config`. [Velero coverage](../backup-system/velero.md#data-and-recovery). The shared media claim is outside that restore set.

## Networking and monitoring

The [app values](../../../../apps/media/jellyfin/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

TCP liveness and HTTP readiness are intentionally separate so library scans do
not trigger needless restarts, as recorded in
[PR #412](https://github.com/edgard/home-ops/pull/412).

## Sources

- [App metadata](../../../../apps/media/jellyfin/app.yaml)
- [Helm values](../../../../apps/media/jellyfin/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
- [Jellyfin cutover](../../decisions/jellyfin-cutover.md)
