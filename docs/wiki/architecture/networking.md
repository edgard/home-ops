# Networking and ingress

Purpose: connect the cluster's routes, local network, and external DNS sources.
Status: current. Reviewed against: `19061c03` and this revision.

Routed apps attach HTTPRoutes to the shared Envoy Gateway listener in
`platform-system`. Cloudflare DNS is managed in Terraform, while the cluster
also runs External DNS and a Tailscale router. The homelab is intended for
local and Tailscale access; a route or DNS record alone does not prove a service
is reachable from every client.

Multus supplies a LAN bridge for workloads needing direct LAN traffic, such as
Jellyfin discovery. Its network attachment and each workload's annotation are
separate sources; a routed HTTPS endpoint and a direct LAN listener can coexist.

The [Samba pod](../apps/selfhosted/samba.md) uses the node's reserved LAN
address and TCP port 445. Kubernetes forwards that port to the pod. The service
uses its own source restrictions, outside the HTTP Gateway and Tailscale routes.

## Machine API boundary

The [Luna connector](../apps/machine-api/luna-tunnel.md) is staged, not a
route on the shared listener. Its [remote configuration](../../../terraform/cloudflare/luna.tf)
selects one verified HTTPS origin and rejects unmatched hosts. The operator
must verify there are no private network routes or other ingress rules on the
dedicated tunnel. Do not aim it at the internal wildcard gateway. It needs no
inbound port, LAN attachment or change to Talos networking.

This limits what an Internet request can address, not what a compromised
process can reach. The connector retains ordinary pod network access to the
cluster and LAN. Container hardening does not enforce egress restrictions.
Require authenticated origin and adapter requests even from inside the cluster.

## Media sign-in

[Radarr](../../../apps/media/radarr/values.yaml),
[Sonarr](../../../apps/media/sonarr/values.yaml) and
[Prowlarr](../../../apps/media/prowlarr/values.yaml) require Forms login
even on the LAN. Before enabling it, restrict access to the operator,
back up each configuration and confirm a working local account in each
application. If the external authentication override prevents setup,
complete setup with that override removed on an isolated instance using
the same configuration and no concurrent writers. Keep new or restored
instances isolated until account setup is complete.

These apps trust forwarded headers from the single node’s Pod network so
Envoy’s HTTPS scheme reaches the login redirect. The HTTPS routes strip
`X-Forwarded-Host` to preserve the matched request host. If the Pod range
changes, compare `kubectl get node homelab -o jsonpath='{.spec.podCIDR}'`
with each app’s `TrustedNetworks` setting. Keep authentication required
for all clients, including other Pods.

After rollout, verify the first redirect stays on the same HTTPS host.
Check that a private browser reaches sign-in from both
LAN and tailnet, then verify authenticated access and each API-key
integration. A green Blackbox probe can mean only that the login page loads.

## Find the node on the LAN

Talos sets the short hostname `homelab`. The LAN resolver owns its forward
and reverse records. To find the name for the reserved node address from a
LAN client, query the PTR record and check that the returned name resolves
back to that address.

```sh
node_name=$(dig +short -x "$TALOS_NODE")
echo "$node_name"
dig +short "$node_name" A
dig +search +short homelab A
```

Use the LAN name for the [SMB shares](../apps/selfhosted/samba.md#lan-access-and-recovery).
For API clients, use the configured Talos or Kubernetes endpoint. Connecting
through another DNS name also requires that name in the server certificate.

Inside Pods, CoreDNS answers Kubernetes Service names such as
`kubernetes.default.svc.cluster.local`, forwards `edgard.org` to
k8s-gateway for HTTPRoute discovery, and sends other queries upstream.
For routed applications, check resolution and HTTPS from a pod as well as a
LAN client. The proxy Service supplies the internal Gateway address. External DNS
publishes the Multus address to UniFi and Tailscale advertises a route to it.

## Sources

- [Talos hostname and bridge](../../../ansible/roles/talos/files/controlplane-patch.yaml)
- [CoreDNS forwarding](../../../apps/kube-system/coredns/values.yaml) and [k8s-gateway discovery](../../../apps/kube-system/k8s-gateway/values.yaml)
- [Gateway and proxy configuration](../../../apps/platform-system/envoy-gateway/manifests)
- [Multus network attachment](../../../apps/kube-system/multus/manifests/multus-lan-bridge.networkattachmentdefinition.yaml)
- [Cloudflare DNS module](../../../terraform/cloudflare/dns.tf)
- [Tailscale router values](../../../apps/platform-system/tailscale-router/values.yaml)
- [Jellyfin values](../../../apps/media/jellyfin/values.yaml)

## Related pages

- [GitOps delivery](gitops-delivery.md)
- [Uptime monitoring](uptime.md)
- [Jellyfin migration decision](../decisions/jellyfin-cutover.md)
