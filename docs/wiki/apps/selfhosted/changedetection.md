# Changedetection

Purpose: Changedetection tracks changes to selected pages.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

Its main app and browser sidecar share the app deployment; an appdata claim and ExternalSecret support state and credentials.

## Data and recovery

The `changedetection` PVC holds `/datastore`. [Velero coverage](../backup-system/velero.md#data-and-recovery).

## Networking and monitoring

The [app values](../../../../apps/selfhosted/changedetection/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

Check browser-sidecar connectivity and persisted watches, not only the HTTP route.

## Sources

- [App metadata](../../../../apps/selfhosted/changedetection/app.yaml)
- [Helm values](../../../../apps/selfhosted/changedetection/values.yaml)
- [Raw manifests](../../../../apps/selfhosted/changedetection/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
