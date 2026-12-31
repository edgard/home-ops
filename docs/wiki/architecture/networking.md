# Networking and ingress

Purpose: connect the cluster's routes, local network, and external DNS sources.
Status: current. Reviewed against: `f3a9d72d` and this revision.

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

The [Hermes guest](../apps/workstations/hermes.md) uses a fixed virtual MAC
to match Debian's generated network profile. Route `cluster.local` and
ordinary DNS through the DHCP resolver. Leave Tailscale DNS acceptance
disabled on the guest. The workstation joins Tailscale directly after enrollment.
Only the owner's clients have direct tailnet access to the guest. Keep
SSH on the guest's own name and require a key even inside the cluster.
The [Hermes route](../../../apps/workstations/hermes/manifests/hermes.httproute.yaml)
uses the shared Gateway for LAN and routed tailnet HTTPS. Those clients
can reach sign-in. Only the registering Nous account can access the desktop.
The [initial guest settings](../../../ansible/roles/hermes_guest/files/hermes.yml)
trust forwarded headers from the node's Pod range. After network changes,
check that range and the private guest address in the
[owner's profile](../apps/workstations/hermes.md#owner-settings-and-plugins).

The guest uses KubeVirt
masquerade, so outbound traffic can reach destinations available to the
launcher Pod, including LAN and cluster services. Verify actual reach from
the guest before enrolling accounts. Tailnet rules do not isolate this egress.

## Direct LAN SSH

Reserve the [Forgejo pod](../apps/selfhosted/forgejo.md) and
[Hermes guest](../apps/workstations/hermes.md) IP/MAC pairs outside the
DHCP pool before attaching them. Their dedicated `git-ssh.edgard.org` and
`hermes-ssh.edgard.org` names select TCP 22 without a tunnel. Verify the
[private aliases](../apps/platform-system/external-dns.md) before client cutover. Keep the
web names on Envoy and the existing owner SSH paths when off the LAN:
neither new address is advertised by the subnet router. Removing a DNS
record or a Gateway route does not close a direct LAN listener.

## Private Git access

The migration hold withdraws both Git routes and the dedicated LAN alias.
Port 22 on the shared Gateway has no backend. The following describes the
active configuration for rollback.

The [HTTPS route](../../../apps/selfhosted/forgejo/values.yaml) keeps the web UI
and Git over HTTPS on `git.edgard.org` on both networks. Forgejo's
[`SSH_DOMAIN`](../../../apps/selfhosted/forgejo/config/app.ini) selects the
[private LAN alias](../../../apps/selfhosted/forgejo/stages/forgejo-ssh.dnsendpoint.yaml)
for displayed SSH clone URLs.

| Client network | Web and Git over HTTPS (443) | Git over SSH (22) |
| --- | --- | --- |
| LAN | Shared Gateway | `git-ssh.edgard.org` directly to `192.168.1.242` or Gateway fallback |
| Tailscale | Shared web grant | Owner only via `git.edgard.org` on the Gateway |

The [subnet router](../../../apps/platform-system/tailscale-router/values.yaml)
advertises `192.168.1.241/32` to Tailscale. The [tailnet ACL](terraform.md#forgejo-ssh)
applies to that path. Resolving the LAN alias over split DNS gives no route
to `192.168.1.242`. Off LAN the owner must manually use
`git@git.edgard.org:owner/repo.git` for SSH. This also works on the LAN
if the alias fails. Existing Gateway remotes remain valid.
Forgejo enforces repository permissions and SSH key checks on both paths.

The [Gateway](../../../apps/platform-system/envoy-gateway/manifests/envoy-gateway.gateway.yaml)
reserves TCP port 22 for a TCPRoute in `selfhosted`. Envoy routes raw TCP
by port. Every name pointing to the Gateway address
therefore reaches the same SSH server when the route is active. Verify the
Forgejo host key independently and keep key authentication required on the LAN.

The [ApplicationSet](../../../argocd/appsets/apps.appset.yaml) selects flat
manifests. The [Forgejo TCPRoute](../../../apps/selfhosted/forgejo/stages/forgejo.tcproute.yaml)
attaches to `forgejo-ssh` and
forwards to port 2222 of the Forgejo Service. The Service maps 2222 to SSH on 22.
For a hold remove the dedicated SSH record and LAN attachment as well as
both routes. Verify the [hold](../operations/velero-recovery.md) after sync.

Check the listener is programmed and the route reports `Accepted` and
`ResolvedRefs` for the intended parent. Verify both SSH names against the
same independent host key pin and compare refs. Test Gateway SSH from the
LAN and owner tailnet, confirm non-owner tailnet denial and check that
the router still excludes `192.168.1.242`. Follow the
[Forgejo rollout and rollback steps](../apps/selfhosted/forgejo.md#direct-lan-ssh)
to revert only `SSH_DOMAIN` if the advertised URL fails.
Reject unknown keys and check other HTTPS routes after a Gateway change.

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
- [Tailnet policy](../../../terraform/tailscale.tf)
- [Jellyfin values](../../../apps/media/jellyfin/values.yaml)

## Related pages

- [GitOps delivery](gitops-delivery.md)
- [Uptime monitoring](uptime.md)
- [Jellyfin migration decision](../decisions/jellyfin-cutover.md)
