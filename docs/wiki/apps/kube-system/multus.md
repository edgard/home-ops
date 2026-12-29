# Multus

Purpose: Multus enables secondary network attachments.
Status: current. Reviewed against: `92dc778d` and this revision.

## Dependencies

The [LAN bridge](../../../../apps/kube-system/multus/manifests/multus-lan-bridge.networkattachmentdefinition.yaml) connects pods to `br0`.
[Home Assistant](../home-automation/homeassistant.md), [Scrypted](../home-automation/scrypted.md), [Jellyfin](../media/jellyfin.md), [Forgejo](../selfhosted/forgejo.md#direct-lan-ssh) and the [Envoy Gateway proxy](../../../../apps/platform-system/envoy-gateway/manifests/envoy-gateway.envoyproxy.yaml) request it in their pod annotations.

## Data and recovery

Multus installs CNI files on the node. Its network attachment definitions live in Git.

## Networking and monitoring

The pod bridge uses static IPAM with annotated `ips`. KubeVirt supplies
no such request for [Hermes](../workstations/hermes.md#stage-lan-ssh).
Its [L2 attachment](../../../../apps/kube-system/multus/manifests/multus-lan-l2.networkattachmentdefinition.yaml)
uses the same `br0` with empty IPAM. The VM sets the virtual MAC and
Debian owns the address. Check the Multus application, bridge plugin,
`br0` and cross-namespace attachment access before releasing the VM.
A failed attachment can prevent the entire launcher from starting.
Restore the definition before a dual-interface boot or start on masquerade alone.

## Operational note

A workload annotation and the bridge definition must agree before changing LAN addresses or interfaces.

## Sources

- [App metadata](../../../../apps/kube-system/multus/app.yaml)
- [Helm values](../../../../apps/kube-system/multus/values.yaml)
- [Raw manifests](../../../../apps/kube-system/multus/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Networking](../../architecture/networking.md)
