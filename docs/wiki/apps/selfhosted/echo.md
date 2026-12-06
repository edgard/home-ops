# Echo

Purpose: Echo is a small routed HTTP diagnostic service.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

It uses the shared Gateway without an appdata claim in values.

## Data and recovery

Redeploy Echo from Git. It has no application data volume.

## Networking and monitoring

The [app values](../../../../apps/selfhosted/echo/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

The response is useful for route checks but does not validate other applications.

## Sources

- [App metadata](../../../../apps/selfhosted/echo/app.yaml)
- [Helm values](../../../../apps/selfhosted/echo/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Networking](../../architecture/networking.md)
