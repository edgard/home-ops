# Tailscale router

Purpose: The Tailscale router advertises access paths into the local network.
Status: current. Reviewed against: `5b437562` and this revision.

## Dependencies

It needs a node TUN device, service-account access to its state Secret, and ExternalSecret credentials.

## Data and recovery

The router keeps its identity in the `tailscale-router-state` Secret and requires the node’s `/dev/net/tun` device.

## Networking and monitoring

Tailnet clients reach the advertised LAN addresses through the router.

## Operational note

Before switching credentials, arrange LAN access. Create a dedicated
[Tailscale OAuth client](https://tailscale.com/docs/features/oauth-clients)
with only `auth_keys` write access for `tag:k8s-router`. Store the secret in
the `password` field of a Homelab Password item named
`tailscale_router_oauth_client_secret` tagged `workload` before merging.
The Secret role limits reads and changes to the state Secret. Creation
remains namespace-wide so the router can enroll after loss of state.

After rollout, verify ESO delivery and both advertised routes from the
tailnet. A running router can reuse its state. Test fresh enrollment with
the new client in isolation before retiring the shared credential.
Rotate the formerly shared OpenTofu credential, verify `task tf:plan` and
revoke the old credential. Keep the state Secret during rotation.

## Sources

- [App metadata](../../../../apps/platform-system/tailscale-router/app.yaml)
- [Helm values](../../../../apps/platform-system/tailscale-router/values.yaml)
- [Raw manifests](../../../../apps/platform-system/tailscale-router/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Networking](../../architecture/networking.md)
