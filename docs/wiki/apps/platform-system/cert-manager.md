# cert-manager

Purpose: cert-manager issues and renews certificates used by platform components.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

The app owns the gateway wildcard Certificate, its production and staging ACME
Issuers, and the ExternalSecret that supplies the Cloudflare DNS challenge token.
Envoy references the resulting TLS Secret in the same namespace.

## Data and recovery

Issuers and Certificates are Kubernetes resources. Issued certificates and their private keys live in Secrets.

## Networking and monitoring

The webhook serves the Kubernetes API server. ACME issuance uses the Cloudflare DNS challenge.

## Operational note

It is installed during platform bootstrap before dependent webhooks and routes.

## Sources

- [App metadata](../../../../apps/platform-system/cert-manager/app.yaml)
- [Helm values](../../../../apps/platform-system/cert-manager/values.yaml)
- [Gateway certificate and issuers](../../../../apps/platform-system/cert-manager/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Secrets](../../architecture/secrets.md)
- [Networking](../../architecture/networking.md)
