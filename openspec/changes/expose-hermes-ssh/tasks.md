# Tasks

One GitOps rollout with protected startup and external VM restart.
Offline checks do not establish live attachment or guest boot behavior.

## 1. Forgejo preparation and offline checks

- [x] 1.1 Split startup binds, LOCAL_ROOT_URL and probes by mode. Exercise synthetic mail on/off, missing pod IP, enroll, verify, private and drill cases including validation/test_forgejo_mail.py.
- [x] 1.2 Render primary-only and released pods with cached inputs. Verify rootless capabilities, Service 2222 → 22 and 3000, unchanged routes and only the released pod requesting .242/f2. Check held inventory with forgejo_hold.py and private/verifier loopback probes and forwards.
- [x] 1.3 Update wiki apps/selfhosted/forgejo and operations/velero-recovery. Walk release, withdrawal, runner hold and isolated drill against the renders.
- [x] 1.4 Restrict secondary ingress before database admission. Check the offline allowlist regression, isolated guard mounts and capabilities, primary-only startup configuration, held chart and enrollment render.

## 2. Hermes preparation and offline checks

- [x] 2.1 Render L2 NAD and VM separately. Check bridge pairing, .243 MAC, unchanged primary MAC, ports, Services, guards and PVCs. Confirm smoke and retained-disk isolation remove both networks and disable automatic attachment.
- [x] 2.2 Stage guest role changes for MAC matching and persistent ingress and forwarding rules. Check Ansible syntax, filter syntax and unit ordering. Simulate missing NIC and failed filter cases; verify real boot separately in 4.3.
- [x] 2.3 Update wiki apps/workstations/hermes, apps/kube-system/multus and operations/velero-recovery. Check against operations/hermes-launch for primary-only rebuild, existing SSD staging, external restart and rollback.

## 3. DNS and PR checks

- [x] 3.1 Check pinned CRD schema and source settings. Validate private A records for the final release stage and verify exact targets, hold exclusions and no Gateway, clone URL, router or Terraform changes. Document IP fallback in wiki apps/platform-system/external-dns and architecture/networking.
- [ ] 3.2 Record Wiki review and log changes, checking monthly review status. Run task test -- validation/test_wiki.py, task fmt and task check before committing (full gate may download dependencies). Review diff and ignored files, remove scratch artifacts and record results.

### Follow-up to #728

The completed checks above record #728. The new SSH advertisement supersedes the clone URL check in 3.1.

- [x] 3.3 Set only `SSH_DOMAIN = git-ssh.edgard.org` in Forgejo config/app.ini. Check bootstrap and synthetic mail on/off renders for the new host, unchanged HTTPS origin, port 22 and private/drill loopback overrides. Confirm no DNS, listener, Service, route, ACL or Hermes changes.
- [x] 3.4 Update docs/wiki/apps/selfhosted/forgejo.md and docs/wiki/architecture/networking.md in the same PR for advertised LAN SSH, unchanged HTTPS, manual Gateway fallback, pinning and rollback. Repeat the checks in 3.2.

## 4. Operator gates only

- [ ] 4.1 Before applying, complete design preflight for both UniFi reservations, conflicts, pins and independent recovery access. Verify installed DNSEndpoint API, permissions and UniFi support or withhold aliases.
- [ ] 4.2 Verify Forgejo probes, HTTPS, Git push/hooks and owner tailnet SSH and check actual IP/MAC, pinned LAN clone/push/fetch, unknown-key rejection and closed HTTP/3000/2222. Verify secondary drops for primary-address traffic, IPv6 and forwarding against working controls.
- [ ] 4.3 Install guest protection before merge. Verify L2 NAD and filters before the external graceful restart. Verify disk identities, MACs, routes, DNS, kubectl, HTTPS, health and backup resumption.
- [ ] 4.4 Test pinned Hermes LAN, forwarded and owner tailnet SSH. Reject root, password and unknown keys. Check LAN 9120, display and container ports blocked after restart. Verify neither new IP gains routed tailnet access and existing owner restrictions hold.
- [ ] 4.5 Verify aliases before switching clients. Check UniFi A/TXT ownership, pinned SSH via each alias and absence from public DNS. Rehearse withdrawal and verify original paths per rollback before closing.
- [ ] 4.6 Before advertising, verify LAN DNS to .242 and the host pin. After sync check UI and API clone URLs, clone/push/fetch via advertised LAN SSH and verify HTTPS on git.edgard.org from LAN and tailnet. Test manual git.edgard.org:22 fallback from LAN and owner tailnet via .241 with matching key and refs, non-owner denial and no tailnet route to .242. Verify the SSH_DOMAIN-only rollback per design.
