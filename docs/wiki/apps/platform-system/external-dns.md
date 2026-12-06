# External DNS

Purpose: External DNS synchronizes route-derived names to the local DNS provider.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

It watches HTTPRoutes and uses a credential from External Secrets for the UniFi webhook.

## Data and recovery

UniFi holds the DNS records. The controller tracks ownership with TXT records.

## Networking and monitoring

The UniFi webhook publishes records for the configured domain from HTTPRoutes and DNS records declared in Kubernetes.

## Operational note

DNS record propagation and client caching require separate checks from route readiness.

## Sources

- [App metadata](../../../../apps/platform-system/external-dns/app.yaml)
- [Helm values](../../../../apps/platform-system/external-dns/values.yaml)
- [Raw manifests](../../../../apps/platform-system/external-dns/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Networking](../../architecture/networking.md)
- [Secrets](../../architecture/secrets.md)
