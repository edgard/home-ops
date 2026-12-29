# External DNS

Purpose: External DNS synchronizes route-derived names and explicit records to the local DNS provider.
Status: current. Reviewed against: `92dc778d` and this revision.

## Dependencies

It watches HTTPRoutes and DNSEndpoints and uses a credential from External Secrets for the UniFi webhook.

## Data and recovery

UniFi holds the DNS records. The controller tracks ownership with TXT records.

## Networking and monitoring

HTTPRoutes supply the shared Gateway address. The `crd` source instead
publishes the [Forgejo SSH](../selfhosted/forgejo.md#direct-lan-ssh)
and [Hermes SSH](../workstations/hermes.md#stage-lan-ssh)
A records directly to UniFi. Neither requires an HTTPRoute or Cloudflare record.

## Operational note

Use each SSH name only after the reserved IP passes the pinned SSH test.
First exclude conflicting A, CNAME and ownership records. Confirm the A record
and External DNS ownership at UniFi, check resolution on a LAN client and
compare the pinned key again. A working address does not prove DNS readiness.
For withdrawal remove the corresponding DNSEndpoint in Git and verify that
UniFi removed the managed records before releasing the address.

## Sources

- [App metadata](../../../../apps/platform-system/external-dns/app.yaml)
- [Helm values](../../../../apps/platform-system/external-dns/values.yaml)
- [Raw manifests](../../../../apps/platform-system/external-dns/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Networking](../../architecture/networking.md)
- [Secrets](../../architecture/secrets.md)
