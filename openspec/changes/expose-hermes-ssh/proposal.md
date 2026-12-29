# Proposal

## Why

LAN clients need standard SSH on port 22 for both Git and the workstation.
Raw SSH has no hostname selector on the shared Gateway. Dedicated addresses
let each server present its existing identity without moving current clients.

## What Changes

- Add SSH-only LAN access on the existing Multus br0 network for Forgejo
  (192.168.1.242) and Hermes (192.168.1.243).
- Publish private A records for git-ssh.edgard.org and hermes-ssh.edgard.org
  through External DNS and UniFi only if supported.
- Follow up #728 by advertising Forgejo SSH clones on git-ssh.edgard.org:22
  for LAN clients. Keep git.edgard.org for HTTPS and manual Gateway SSH
  fallback, including owner tailnet SSH via .241. No tailnet route to .242.
- Preserve guest tailnet SSH, kubectl forwarding and tailnet policy.
  No new Gateway or public DNS.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `forgejo` adds direct Git SSH with isolation during maintenance and recovery.
- `hermes-workstation` adds direct guest SSH alongside existing private access.

## Impact

Forgejo startup, probes and pod networking, Multus, KubeVirt, guest provisioning,
private DNS and recovery runbooks change. Expect a Forgejo pod replacement and
a graceful, externally controlled VM restart. Both addresses require operator reservation.
