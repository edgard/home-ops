# k8s-gateway

Purpose: k8s-gateway answers DNS for HTTPRoute names in the homelab zone.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

CoreDNS forwards the zone to its static service address; unknown names fall through to the local resolver.

## Data and recovery

The DNS service rebuilds its answers from HTTPRoutes.

## Networking and monitoring

CoreDNS sends queries to the static ClusterIP on port 53. Unmatched names are forwarded to the local resolver.

## Operational note

The static service address is a cross-app contract with CoreDNS, not an independent setting.

## Sources

- [App metadata](../../../../apps/kube-system/k8s-gateway/app.yaml)
- [Helm values](../../../../apps/kube-system/k8s-gateway/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [CoreDNS](coredns.md)
- [Networking](../../architecture/networking.md)
