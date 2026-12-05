# Scrypted

Purpose: Scrypted hosts home video integrations.
Status: current. Reviewed against: `41fab18e`.

## Dependencies

Scrypted uses the shared Gateway and OpenEBS ZFS appdata provisioning. Its pod also requires the [Multus LAN bridge](../kube-system/multus.md) to attach its secondary interface with the IP and MAC addresses declared in the app values.

## Data and recovery

The values declare app-owned PVC (`data`). Check [restore eligibility](../../architecture/backup-recovery.md) against the current claim and storage class.

## Networking and monitoring

The [app values](../../../../apps/home-automation/scrypted/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

Persistent application state is distinct from any camera or device data outside this repository.

## Sources

- [App metadata](../../../../apps/home-automation/scrypted/app.yaml)
- [Helm values](../../../../apps/home-automation/scrypted/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
