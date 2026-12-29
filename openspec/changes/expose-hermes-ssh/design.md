# Design

## Context

Envoy owns 192.168.1.241:22 for Forgejo. A second Gateway port would
require custom clients. Use two br0 identities on 192.168.1.0/24 instead.

| Workload | Address | MAC | Private A |
| --- | --- | --- | --- |
| Forgejo | 192.168.1.242/24 | 02:42:c0:a8:01:f2 | git-ssh.edgard.org |
| Hermes | 192.168.1.243/24 | 02:42:c0:a8:01:f3 | hermes-ssh.edgard.org |

## Goals / Non-Goals

Add direct LAN TCP 22. Preserve HTTPS and client defaults. Leave Envoy,
Cloudflare, Terraform ACLs and router advertisements alone. Split DNS can
return the aliases to tailnet clients, but only .241 and .1 have advertised
/32 routes. Keep owner SSH via .241 and tag:hermes.

## Decisions

**Forgejo.** Annotate only the released Recreate pod with kube-system/multus-lan-bridge,
static `ips` and MAC. Keep the primary default route. Split the shared
`LISTEN` in start.sh and app.ini for both mail renders.

| Mode | HTTP 3000, LOCAL_ROOT_URL and all three exec health probes | Built-in SSH |
| --- | --- | --- |
| serve | Primary IPv4 from Downward API status.podIP | IPv4 :22 on both interfaces |
| private / drill | 127.0.0.1 | 127.0.0.1:2222 |

Fail closed on missing or invalid primary IP in serve. Use the same mode-aware
host for internal HTTP callbacks and /api/healthz. Keep enroll/verify loopback
defaults without requiring a pod IP. Preserve DOMAIN, ROOT_URL, SSH_PORT,
host keys and drill overrides. Keep Service 3000 and 2222, mapping 2222 to
container TCP 22 so the existing TCPRoute still works. No serving socket on
2222. Keep UID 1000, drop ALL, no privilege escalation. Set the pod sysctl
`net.ipv4.ip_unprivileged_port_start` to 22 and verify binding through dumb-init.

HTTP binding cannot reject packets for the primary IP arriving over br0.
Before database admission, run a separate netshoot init with only `NET_ADMIN`,
no privilege escalation, read-only root and no application mounts. Atomically
install an `inet` filter or block startup. Accept `eth0` and loopback input;
on other interfaces allow only TCP 22 and tracked replies from the LAN to
.242. Drop forwarding. No secondary interface is required. Keep the guard
on primary-only starts; the held enrollment render enables the bootstrap
mount but neither init. This input filter is not the recovery egress fence.

**Clone URLs after #728.** Change only `SSH_DOMAIN = git-ssh.edgard.org`
in `apps/selfhosted/forgejo/config/app.ini` after verifying the private LAN
alias and host pin. HTTPS stays on `git.edgard.org`. Existing remotes keep
working. If the alias is unavailable or the owner is off LAN, manually use
`git@git.edgard.org:owner/repo.git` on port 22. Split DNS grants no route to .242.
For an advertisement failure, revert only SSH_DOMAIN to `git.edgard.org`
via PR, then recheck displayed URLs and pinned Gateway access after sync.
Leave #728 networking intact. The withdrawal below covers infrastructure failure.

**Hermes.** Preserve default pod masquerade, MAC 7a:9b:7a:d8:37:69 and TCP
22/9120. Pair a named secondary Multus network with a native KubeVirt
`bridge: {}` interface carrying f3. Reference a separate kube-system L2-only
bridge NAD on br0 with empty IPAM. The pod NAD needs annotated `ips` that
KubeVirt does not supply. Assign .243 only inside Debian.

Have hermes_guest install a MAC-matched systemd-networkd profile with static
/24, no DHCP, RA, link-local, gateway, extra routes or DNS. Keep primary
netplan DHCP, ~cluster.local, DNSDefaultRoute and Tailscale DNS opt-out.
Keep Webapp on 10.0.2.2 and loopback with existing 10.244.0.0/24 proxy trust.
Before link activation enforce persistent guest filtering by stable LAN
interface identity. Allow replies and new LAN TCP 22 to .243 only, drop
other input and forwarding there including IPv6 and container publishes.
Fail closed if filtering fails. Preserve loopback, primary and tailscale0
rules. Binding the Webapp alone cannot protect future wildcard listeners.

**DNS.** External DNS enables the crd source and UniFi webhook with TXT
ownership and sync. Check installed DNSEndpoint API, RBAC and webhook A/TXT
support before adding app-owned records. Stage Forgejo's record out with
its TCPRoute on hold to satisfy forgejo_hold.py's exact inventory. If
unsupported, omit records and use verified IPs. No synthetic HTTPRoutes.

## Risks / Trade-offs

- Direct LAN bypasses Gateway and readiness → verify host pins independently.
  Route withdrawal alone cannot isolate a listener. Remove attachments on hold.
- Connected /24 changes local return paths → test routing, DNS, cluster
  callbacks and proxy trust. Multus failure can block pod or VM creation,
  including fallback access. Keep independent cluster administration ready.
- Mixed revisions could expose old wildcard listeners → pass a `pod` argument
  that the old bootstrap rejects before binding. Stage guest protection before changing the VM template.
  Independent Argo applications provide no cross-app ordering guarantee.

## Migration Plan

1. Before reconciliation verify and reserve both pairs in UniFi, exclude DHCP
   conflicts and check leases, static users, neighbor tables and DNS ownership.
   Stop on ambiguity. Verify fallback paths and record pins.
2. Install guest protection on the existing SSD without reseeding. Use
   primary-only provisioning on rebuilds. Merge both attachments, listener
   changes and private aliases together. Expect a Forgejo replacement.
3. Check the live NAD, VM template, backup and launcher guards. Drain work
   and request a graceful KubeVirt restart externally with Always unchanged.
   Expect downtime. Verify both IPs, DNS ownership and pinned access before
   switching clients. Keep the existing paths available for recovery.
4. On failure withdraw affected records and verify TXT cleanup. Stop unsafe
   workloads immediately. Revert attachments via PR and verify detachment
   before reverting bindings or filters. Restart Hermes externally on
   masquerade alone before removing guest files or unused NAD. Preserve
   disks, claims and keys.
   Recheck original paths and closed LAN ports before releasing reservations.
