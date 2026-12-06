# Twitch Drops Miner

Purpose: Twitch Drops Miner runs a persistent streaming-reward session.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

It uses an appdata claim and a routed interface.

## Data and recovery

The `twitch-drops-miner` PVC holds the config and cache directories. [Velero coverage](../backup-system/velero.md#data-and-recovery).

## Networking and monitoring

The [app values](../../../../apps/selfhosted/twitch-drops-miner/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

Session state and the routed UI should both be checked after image or storage changes.

## Sources

- [App metadata](../../../../apps/selfhosted/twitch-drops-miner/app.yaml)
- [Helm values](../../../../apps/selfhosted/twitch-drops-miner/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
