# Luna tunnel

Purpose: stage a dedicated outbound Cloudflare connector for approved machine requests.
Status: current. Reviewed against: `19061c03` and this revision.

## Disabled by default

The Deployment has zero replicas. No production gateway, credentials, parcel
backend or public DNS binding is provisioned by this application. Keep it scaled
to zero in Git during recovery and until activation has separate approval.
Do not use a manual scale operation to bypass GitOps. There is no PVC or
application data to restore. The connector needs a dedicated tunnel credential
file delivered through External Secrets before it can start.

The tunnel uses remote configuration. Only the exact public hostname maps to
the dedicated TLS origin; the fallback rejects other hosts. Access checks are
not a path or method filter. The independent Envoy listener must authenticate
requests and reject unapproved operations. Never substitute the internal
wildcard listener or disable certificate checks. Process compromise can still
reach internal networks; the restricted pod settings are not a firewall.

## Operation and recovery

Before activation, check the dedicated tunnel has no private routes, alternate
hostnames or other connectors. Verify the Cloudflare plan, audience, cache
bypass, logging controls, backend authentication and scheduled credential
handoff on a stub. Require negative and direct-origin tests before publishing.
The metrics socket is loopback-only. No public health route is provided.
Check Argo sync and Deployment readiness separately from the Cloudflare
connector status; neither proves end-to-end authorization.

On suspected compromise deny the Access policy and origin grant, disconnect
the tunnel, remove DNS, revoke affected credentials and restore the disabled
Git configuration. Check external denial and existing internal routes before
recovery. Reconcile remote settings and rotate the credential before restarting.

## Sources

- [Application](../../../../apps/machine-api/luna-tunnel/app.yaml) and [pod settings](../../../../apps/machine-api/luna-tunnel/values.yaml)
- [Namespace](../../../../argocd/namespaces/machine-api.namespace.yaml) and [project permissions](../../../../argocd/projects/machine-api.appproject.yaml)
- [Cloudflare resources](../../../../terraform/cloudflare/luna.tf)

## Related pages

- [Networking](../../architecture/networking.md)
- [Terraform](../../architecture/terraform.md)
- [Secrets](../../architecture/secrets.md)
