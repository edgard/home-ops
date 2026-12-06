# Tailscale router

Purpose: The Tailscale router advertises access paths into the local network.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

It needs a node TUN device, service-account access to its state Secret, and ExternalSecret credentials.

## Data and recovery

The router keeps its identity in the `tailscale-router-state` Secret and requires the node’s `/dev/net/tun` device.

## Networking and monitoring

Tailnet clients reach the advertised LAN addresses through the router.

## Operational note

Its elevated network capability is purposeful; route advertisement changes affect remote access.

## Sources

- [App metadata](../../../../apps/platform-system/tailscale-router/app.yaml)
- [Helm values](../../../../apps/platform-system/tailscale-router/values.yaml)
- [Raw manifests](../../../../apps/platform-system/tailscale-router/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Networking](../../architecture/networking.md)
