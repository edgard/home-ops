# Networking and ingress

Purpose: connect the cluster's routes, local network, and external DNS sources.
Status: current. Reviewed against: `aceee851` and this revision.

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

## Assistant and coding traffic

The owner's clients reach [Hermes](../apps/selfhosted/hermes.md) and
[T3](../apps/selfhosted/t3.md) through Envoy. Inside Hermes only, a
[host alias](../../../apps/selfhosted/hermes/values.yaml) resolves the same
T3 hostname to a [dedicated ClusterIP](../../../apps/selfhosted/t3/manifests/t3-internal.service.yaml).
The T3 proxy serves MCP and OAuth discovery and token operations there.
Interactive authorization stays on the owner-facing path. Reserving an
address in the [lower Service range](https://kubernetes.io/docs/concepts/services-networking/cluster-ip-allocation/)
reduces conflicts with dynamic allocation. Keep the Service, host alias and
[network script](../../../apps/selfhosted/scripts/agent-network.sh) in sync.

Each pod runs the script once in its own network namespace before application
startup. Only this init container has network administration rights. It
permits replies, loopback, cluster DNS and public IPv4 web traffic, and blocks
other private destinations including the shared Gateway. External IPv6 is
closed on this IPv4 cluster. The filter also limits new inbound connections
to the declared listeners. It does not filter public URLs or content.

Hermes checks the T3 hostname and certificate against the projected public
issuer before allowing the private connection. Missing trust or an unavailable
listener leaves delegation closed. Correct issuance and routing, then restart
Hermes to repeat the check. A filter installation error blocks pod startup.
Verify both paths separately after a certificate or address change.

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
