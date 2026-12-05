# Home Assistant

Purpose: Home Assistant hosts home automation state and integrations.
Status: current. Reviewed against: `41fab18e`.

## Dependencies

Home Assistant uses the shared Gateway, OpenEBS ZFS appdata class and a repository ConfigMap for configuration. Its pod also requires the [Multus LAN bridge](../kube-system/multus.md) to attach its secondary interface with the IP and MAC addresses declared in the app values.

## Data and recovery

The values declare app-owned PVC (`data`). Check [restore eligibility](../../architecture/backup-recovery.md) against the current claim and storage class.

## Networking and monitoring

The [app values](../../../../apps/home-automation/homeassistant/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

Review the ConfigMap and persistent state together when changing integrations.

## Sources

- [App metadata](../../../../apps/home-automation/homeassistant/app.yaml)
- [Helm values](../../../../apps/home-automation/homeassistant/values.yaml)
- [Raw manifests](../../../../apps/home-automation/homeassistant/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
