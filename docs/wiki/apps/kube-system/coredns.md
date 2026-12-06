# CoreDNS

Purpose: CoreDNS resolves cluster names and forwards the homelab zone.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

Depends on the Kubernetes DNS service and the k8s-gateway service configured in its Corefile.

## Data and recovery

Git supplies the Corefile ConfigMap. There is no application volume to restore.

## Networking and monitoring

CoreDNS serves cluster DNS and forwards queries for the homelab zone to k8s-gateway.

## Operational note

Its repository ConfigMap is the DNS configuration; route changes can affect homelab name resolution.

## Sources

- [App metadata](../../../../apps/kube-system/coredns/app.yaml)
- [Helm values](../../../../apps/kube-system/coredns/values.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [k8s-gateway](k8s-gateway.md)
- [Networking](../../architecture/networking.md)
