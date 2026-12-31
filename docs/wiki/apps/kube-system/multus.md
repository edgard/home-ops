# Multus

Purpose: Multus enables secondary network attachments.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

The [LAN bridge](../../../../apps/kube-system/multus/manifests/multus-lan-bridge.networkattachmentdefinition.yaml) connects pods to `br0`.
[Home Assistant](../home-automation/homeassistant.md), [Scrypted](../home-automation/scrypted.md), [Jellyfin](../media/jellyfin.md) and the [Envoy Gateway proxy](../../../../apps/platform-system/envoy-gateway/manifests/envoy-gateway.envoyproxy.yaml) request it in their pod annotations.

## Data and recovery

Multus installs CNI files on the node. Its network attachment definition lives in Git.

## Networking and monitoring

Pods request the LAN bridge through a network attachment annotation.

## Operational note

A workload annotation and the bridge definition must agree before changing LAN addresses or interfaces.

## Sources

- [App metadata](../../../../apps/kube-system/multus/app.yaml)
- [Helm values](../../../../apps/kube-system/multus/values.yaml)
- [Raw manifests](../../../../apps/kube-system/multus/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Networking](../../architecture/networking.md)
