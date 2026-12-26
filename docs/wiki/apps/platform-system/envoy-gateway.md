# Envoy Gateway

Purpose: route web traffic and Forgejo SSH through the shared LAN gateway.
Status: current. Reviewed against: `9f9d77ed` and this revision.

The controller watches the Envoy GatewayClass and creates the proxy Deployment
and Service. The [Gateway](../../../../apps/platform-system/envoy-gateway/manifests/envoy-gateway.gateway.yaml) accepts HTTPRoutes on its web listeners from all namespaces.
Its [Forgejo SSH listener](../../architecture/networking.md#private-git-access)
accepts only TCPRoutes from `selfhosted`. The HTTPS
listeners use the Secret maintained by cert-manager. The chart's certgen hook
creates separate credentials for controller-to-proxy communication.

[Renovate](../../../../.renovaterc.json5) parses the proxy's `distroless-v`
tags and includes patch and minor updates in the routine non-major PR.
Major versions require review. When reviewing the Gateway and CRD charts
together, compare the pinned proxy version with the controller's default.

The proxy uses a Multus interface with a fixed IP and MAC. A single replica and
the Recreate strategy release that interface before a replacement acquires it.
Clients reach the pod's listener ports directly on the LAN, so the proxy binds
the same low ports as the Service. Tailscale permits the web ports and
[limits SSH to the tailnet owner](../../architecture/terraform.md#forgejo-ssh). The two
read-only health endpoints are reachable on the trusted LAN. Proxy Prometheus
metrics are disabled. The gateway timeout policy permits long-running requests.

The app has no persistent volume. If the Gateway is replaced, wait for the old
pod to terminate before assigning its address to the new proxy. Compare the
HTTPRoute parent conditions and check an actual HTTPS request from both the LAN
and the cluster. A successful Kubernetes readiness probe only checks the pod.

## Sources

- [Controller chart](../../../../apps/platform-system/envoy-gateway/app.yaml) and [Helm values](../../../../apps/platform-system/envoy-gateway/values.yaml)
- [Gateway, timeout policy and proxy deployment settings](../../../../apps/platform-system/envoy-gateway/manifests)
- [Tailscale route and ACL](../../../../terraform/tailscale.tf)
- [Upstream proxy API](https://gateway.envoyproxy.io/docs/api/extension_types/#envoyproxykubernetesprovider) documents Service and listener port mapping.

## Related pages

- [Envoy Gateway CRDs](envoy-gateway-crds.md)
- [cert-manager](cert-manager.md)
- [Networking and ingress](../../architecture/networking.md)
