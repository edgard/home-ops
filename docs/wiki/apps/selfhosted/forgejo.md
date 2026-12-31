# Forgejo

Purpose: host private repositories, issues, LFS, packages and Actions on the homelab.
Status: current. Reviewed against: `26cb152f` and this revision.

The GitOps source stays on GitHub. The [server](../../../../apps/selfhosted/forgejo/values.yaml)
serves [HTTPS](https://git.edgard.org) through the private Gateway on both
networks. Forgejo [advertises](../../../../apps/selfhosted/forgejo/config/app.ini)
`ssh://git@git-ssh.edgard.org/owner/repo.git` for LAN SSH on port 22.
On the owner’s tailnet device off LAN, or if the LAN alias is unavailable,
manually use `git@git.edgard.org:owner/repo.git` through the
[Gateway](../../architecture/networking.md#private-git-access) on port 22.
Existing Gateway remotes need no changes.
The [owner runner](forgejo-runner.md)
serves trusted repositories with Actions explicitly enabled.
Keep existing remotes until a stopped backup and an
[isolated restore](../../operations/velero-recovery.md#recover-forgejo)
have passed. Do not initialize a replacement volume during recovery.

**Migration hold.** The server and runner are stopped. Both client
routes, the LAN attachment, the SSH record, outbound mail and the web probe
are withdrawn. Keep the claim and enrollment intact. The access instructions
below apply only if service is deliberately resumed.

## First installation

Start from a [held revision](#release-and-hold), such as
[the original installation](https://github.com/edgard/home-ops/pull/669).
Argo keeps the server configuration, credential mapping and retained ZFS
claim in place without running either application.

1. Confirm this is a new installation. [Provision the six workload items](../../operations/secrets-maintenance.md#forgejo-server-enrollment)
   before merging the held revision. Keep the owner login in the personal
   vault. Verify the merged revision in both Argo applications, the
   ExternalSecret is Ready and the claim has no prior data or retained
   backing volume. Check no Forgejo controller, Service, client route or
   other claim consumer exists. Do not proceed during storage recovery.
2. Use that exact checkout, run `task deps` and render the idle pod below.
   Review the name, image, claim, mounts and absence of other containers.
   This pod is the first consumer of the `WaitForFirstConsumer` claim.
   It exits after one hour. Recheck the claim UID, PV, CSI handle and
   dataset creation before enrolling. Keep that evidence off-cluster.

```sh
app=apps/selfhosted/forgejo
forgejo_kubectl() { kubectl --context admin@homelab -n selfhosted "$@"; }
forgejo_idle_pod() {
  .venv/bin/python "$app/operator/enroll.py" pod
}
forgejo_idle_pod | forgejo_kubectl create --dry-run=server -o yaml -f -
POD_UID=$(forgejo_idle_pod | forgejo_kubectl create -f - -o jsonpath='{.metadata.uid}')
test -n "$POD_UID"
forgejo_kubectl wait --for=condition=Ready pod/forgejo-enroll --timeout=5m
forgejo_kubectl get pvc forgejo -o wide
forgejo_kubectl get pvc forgejo -o jsonpath='{.metadata.uid}{"\n"}'
```

3. Run the [enrollment command](../../operations/secrets-maintenance.md#forgejo-server-enrollment)
   with the verified claim UID, `--pod-uid "${POD_UID:?}"` from creation
   and a new private evidence file. Keep the same held checkout. The
   [helper](../../../../apps/selfhosted/forgejo/operator/enroll.py) checks
   the full writable `forgejo` claim, read-only key and bootstrap sources and
   memory-backed runtime independently of the render. It compares the
   admitted Pod with the render, checks each pinned bootstrap file and
   rechecks the Pod UID before execution. It uses the operator's 1Password
   session to compare all six delivered values. The script checks the server
   version and staged key hashes against those supplied over stdin, then runs
   `forgejo migrate` on an empty claim and checks the installation, server,
   key and SSH identities. Stop on any failure. A partial installation must
   stay withdrawn for inspection.
4. In a private terminal, set `OWNER` and `OWNER_EMAIL` to the intended
   account. Run the following command exactly once. Save the generated
   one-time password directly in the personal vault. Do not capture terminal
   output in logs or a PR. Remove the idle pod after verifying the account.

```sh
forgejo_kubectl exec forgejo-enroll -- forgejo -c /run/forgejo/app.ini admin user create \
  --username "${OWNER:?}" --email "${OWNER_EMAIL:?}" --admin \
  --random-password --random-password-length 32 --must-change-password
forgejo_kubectl exec forgejo-enroll -- forgejo -c /run/forgejo/app.ini admin user list
forgejo_kubectl delete pod forgejo-enroll --wait=true
```

## Release and hold

Make changes to [values](../../../../apps/selfhosted/forgejo/values.yaml)
through reviewed PRs. Verify each stage in Argo before proceeding. Run
`task generate` and the normal validation gate in each revision.

| Stage | Controller | Mode | Service and HTTPRoute | TCPRoute |
| --- | --- | --- | --- | --- |
| Held | disabled | `private` | disabled | `stages/` |
| Private checks | enabled | `private` | disabled | `stages/` |
| Gateway first | enabled | `serve` | enabled | `manifests/` |

- **Private checks.** Set `controllers.main.enabled` to `&running true`.
  Preserve the anchor so the LAN guard and the bootstrap, data, scratch,
  key and runtime mounts follow the controller. Use `&running false` on
  hold. Enrollment restores its bootstrap mount without either init container.
  The retained claim and credential mappings remain independent of this switch.
  For restored data, first [prove the recovery fence](#fence-restored-access).
  The server binds to loopback. Forward with
  `forgejo_kubectl port-forward --address 127.0.0.1 deployment/forgejo 3000:3000 2222:2222`.
  Check `curl -fsS http://127.0.0.1:3000/api/healthz` and compare
  `ssh-keyscan -p 2222 -t ed25519 127.0.0.1 2>/dev/null | ssh-keygen -lf -`
  against the independent SSH fingerprint. Use local API calls for private
  checks. The canonical HTTPS origin is retained, so redirects can lead to
  the withdrawn hostname.
- **Release.** Set `configMaps.mode.data.mode` to `serve`, enable
  `service.main.enabled` and `route.main.enabled`, and move
  `stages/forgejo.tcproute.yaml` into `manifests/`. Verify the
  [Gateway and SSH grant](../../architecture/networking.md#private-git-access) and review
  [the infrastructure plan](../../architecture/terraform.md#forgejo-ssh)
  before applying it. Confirm the shared Gateway continues to serve unrelated
  routes. Verify private DNS, TLS and exactly one [uptime target](../../architecture/uptime.md).
  Complete [direct LAN SSH](#direct-lan-ssh) separately.
- **Hold.** [Withdraw the runner](forgejo-runner.md#operation-and-recovery)
  first. Disable both [mail settings](#outbound-mail) before private checks
  or enrollment. Remove the Multus annotation and move both the private
  DNSEndpoint and TCPRoute to `stages/`. Reverse the table changes. Confirm
  A/TXT cleanup and that direct SSH is closed. Keep enrollment, private
  checks and drills detached. Preserve the app descriptor, claim, key
  references and configuration. Verify two reconciliations with no
  writer or pod and the same UID, PV and CSI handle.
  Keep a commissioned runner's ExternalSecret and independent registration
  record throughout. The original installation predates that mapping, so
  start maintenance from current master. For cold recovery, merge both
  holds before handing storage back to Argo. Keep the runner off until
  [the server and registration checks](../../operations/velero-recovery.md#resume-forgejo)
  pass.
  Use the [recovery sequence](../../operations/velero-recovery.md#hold-and-replace-production-data)
  for backups and data replacement.

### Direct LAN SSH

Binding HTTP to the primary IP does not prevent packets for that IP arriving
over the LAN. The [first init container](../../../../apps/selfhosted/forgejo/values.yaml)
installs an `inet` filter before database admission. Only this init has
`NET_ADMIN`; it has a read-only root and no application mounts. Failure
blocks startup. The filter preserves `eth0` and loopback, drops forwarding
and admits only LAN TCP 22 and tracked replies to `.242` on other interfaces.
It also runs without Multus and does not replace the [recovery fence](#fence-restored-access).

1. Check the reserved `192.168.1.242` and `02:42:c0:a8:01:f2` pair for
   conflicts, independent cluster access and the saved host fingerprint.
2. Release the [listener changes](../../../../apps/selfhosted/forgejo/scripts/start.sh)
   with the [br0 bridge](../../../../apps/kube-system/multus/manifests/multus-lan-bridge.networkattachmentdefinition.yaml).
   The `pod` argument makes an old bootstrap reject the new Pod instead
   of binding wildcard HTTP. Expect a Recreate outage. Confirm HTTP 3000
   binds only to `status.podIP`. The Pod sysctl lets UID 1000 bind TCP 22
   with all capabilities dropped. Envoy still uses Service 2222 → Pod 22.
3. Check both IPs, MAC, primary default route, DNS, internal callbacks,
   probes, HTTPS, push hooks and owner tailnet SSH. Verify the [private alias](../platform-system/external-dns.md)
   `git-ssh.edgard.org` and UniFi A/TXT ownership. Pin the saved key over
   both IP and alias before switching clients. Clone, push and fetch on a
   test repo, compare refs through Envoy and reject an unknown key. Check
   80, 443, 3000 and 2222 are closed and tailnet routing unchanged. Verify
   the LAN interface also drops traffic addressed to the primary IP, IPv6
   and forwarded traffic. Confirm primary HTTP still works as a control.
4. Before advertising the alias, verify LAN DNS returns `192.168.1.242`
   and confirm the host key against the independent pin. After sync, check
   the UI and API clone URLs. Repeat clone, push and fetch using the
   advertised LAN URL. Verify HTTPS on `git.edgard.org` and compare the
   Gateway SSH host key and refs from the LAN and owner tailnet.

If only the advertised URL is wrong, restore `SSH_DOMAIN = git.edgard.org`
by PR without changing networking. After sync, recheck the UI and API
clone URLs and pinned Gateway SSH access.

Direct SSH bypasses Gateway and readiness. Stop unsafe workloads immediately.
For infrastructure rollback, withdraw the alias, confirm A/TXT cleanup
and remove the attachment by PR. Verify the replacement Pod has no secondary interface
before reverting the guard or listeners. If the guard cannot start, keep
the attachment withdrawn while fixing it. Verify direct ports closed and
original paths working before releasing the reservation. Retain the claim
and host key.

### Fence restored access

Before loss, keep a dated, independent private inventory of approved access,
revocations, integrations and expected pending work. Update it on changes.
For live replacement, cold recovery and rollback, reconcile against that
record and current owner decisions. If either is missing, stay held. The
restored server can show what returned but cannot establish what is authorized.

1. Before starting restored code, withdraw routes, mail and runner polling.
   Prove an independent deny-all ingress and egress fence on the actual
   recovery network, including DNS and both IP families. Use disposable
   reachable controls before blocking them and check drops and working
   loopback afterward. Private mode binds to loopback but cannot stop all
   outbound work. Keep the fence in force across Pod replacements. If it
   cannot be proved, keep production stopped.
2. For a [disposable verifier](../../../../apps/selfhosted/forgejo/recovery/verifier.pod.yaml),
   supply `CONTROL_IPV4` in `forgejo-evidence` for a disposable TCP listener
   on port 443 **inside** the fenced site. The
   [isolation init](../../../../apps/selfhosted/forgejo/recovery/isolate.py)
   also requires working cluster DNS and a temporary IPv6 link-local peer.
   Check positive controls, default drops, separate TCP and DNS drop counters
   and both loopbacks. Never open production or Internet access to make a
   baseline pass. This fence covers only the verifier Pod.
3. During [private recovery](../../operations/velero-recovery.md#resume-forgejo),
   compare accounts, roles, sessions, tokens, SSH and deploy keys, and every
   eligible runner registration. Disable unknown access, revoke obsolete
   credentials and verify rejection from a controlled client. Reconcile
   hooks, destinations, integrations, mirrors, pending deliveries, scheduled
   workflows and queued jobs. Cancel or quarantine unsafe work before it
   can retry. Preserve evidence of decisions and negative checks privately.
4. Require the independent data and identity checks, queue review and
   revocation evidence before lifting the fence. Release client access,
   verify Git and unrelated Gateway traffic, and re-enable mail separately.
   Check the queues again and [resume the runner](forgejo-runner.md#operation-and-recovery)
   last. Repeat the full hold and review if reverting to an older copy.

## Outbound mail

The [production values](../../../../apps/selfhosted/forgejo/values.yaml) enable mail in `serve` mode.
The pinned [native SMTP transport](https://codeberg.org/forgejo/forgejo/src/tag/v17.0.5/services/mailer/mailer.go)
can fall back to plaintext when STARTTLS is absent. Instead, the
[template](../../../../apps/selfhosted/forgejo/config/app.ini) selects `sendmail`
with CRLF preserved. The [adapter](../../../../apps/selfhosted/forgejo/scripts/sendmail.sh)
uses the rootless image's curl with `--ssl-reqd` and normal certificate checks
against `smtp.mail.me.com:587`. Only the sender goes in the runtime INI.
The login and app password stay in a private curl config on the memory volume.
Keep the adapter executable and retest after image changes: use an isolated
SMTP sink to check delivery, then require no AUTH, envelope or content when
STARTTLS is missing, rejected or the certificate is invalid.

The [mailer settings](https://codeberg.org/forgejo/forgejo/src/tag/v17.0.5/modules/setting/mailer.go)
gate notifications with `ENABLE_NOTIFY_MAIL`. The [account settings handler](https://codeberg.org/forgejo/forgejo/src/tag/v17.0.5/routers/web/user/setting/account.go)
requires `REGISTER_EMAIL_CONFIRM` to send confirmation links for additional
addresses. Both follow mail enablement. `DISABLE_REGISTRATION` stays true.

1. [Provision and verify delivery](../../operations/secrets-maintenance.md#forgejo-mail)
   while both switches are off. Review recipients and queued work, especially
   after a restore. Private issue text and addresses can leave through iCloud.
2. Only in released `serve` mode, set `persistence.mail.enabled: true` and
   `controllers.main.containers.app.env.FORGEJO_MAIL_ENABLED: "true"` together
   by PR. Check the render for an optional read-only Secret at `/mail` and
   its absence in held, enrollment, private and verifier pods. Allow a brief
   Recreate outage. Repeat [acceptance](#acceptance) including authenticated
   HTTPS and SSH, anonymous denial, installer lock and disabled registration.
3. Check actual receipt of an admin test, another user's watched issue event
   and a controlled secondary address verification. Inspect From and sender
   authentication headers. Follow the verification link and confirm the address
   becomes verified. Require links on `https://git.edgard.org/` with private
   content protected. Remove fixtures. Keep addresses, tokens, links and raw
   diagnostics out of evidence.
4. To roll back, set both switches to false by PR even if the Secret remains.
   Check the replacement pod, health, Git, unchanged identity and absence of
   submission on a fresh event. Follow the [withdrawal steps](../../operations/secrets-maintenance.md#forgejo-mail)
   to retire credentials. Preserve the claim, six keys and runner.

The [startup script](../../../../apps/selfhosted/forgejo/scripts/start.sh)
reads one projected mail version only after identity checks. Missing or
unsafe values leave mail off with a generic warning. Inspect ESO freshness
and the warning privately. If configuration succeeded but mail fails,
check provider rejection and receipt separately. Health probes cover Git
service availability and never test SMTP.

## Acceptance

Check `https://git.edgard.org/api/healthz` with normal TLS verification
from the LAN and a pod. If a client cached a failed DNS lookup during the
hold, compare its resolver with [private DNS](../../architecture/networking.md#private-git-access).
Use the current Gateway address to distinguish a DNS delay from a routing
failure. The following check keeps the hostname and certificate validation.

```sh
gateway=$(kubectl --context admin@homelab -n platform-system get gateway gateway \
  -o jsonpath='{.metadata.annotations.external-dns\.kubernetes\.io/target}')
curl -fsS --resolve "git.edgard.org:443:${gateway:?}" https://git.edgard.org/api/healthz
```

Retry without `--resolve` before relying on DNS. Check the content of
`/user/sign_up`. Forgejo can return HTTP 200 with a registration-disabled
notice and no username or password inputs.

Sign in at `https://git.edgard.org`, replace the temporary password and
verify the owner's profile is private. Check the installer is locked,
registration disabled and anonymous access to private content denied.
Use HTTPS for initial Git and Actions checks. Verify a private push, tag,
fresh clone, matching refs and an LFS download by checksum. Confirm those
refs and bytes on an isolated restore before commissioning the runner.

The owner enrolled an Ed25519 key. On the LAN, the server fingerprint
matched the independent record, an unregistered key was rejected and a
16 MiB push with an annotated tag passed a clean SSH clone, Git integrity,
object ID and checksum checks. The disposable refs were removed.

For the remaining [tailnet checks](../../architecture/terraform.md#forgejo-ssh),
use a device away from the LAN with Tailscale connected. Direct LAN traffic
bypasses the subnet router. Push a fresh commit and tag over SSH on the LAN,
clone and push a second commit over HTTPS on the tailnet, then fetch over
SSH using the manual Gateway URL and compare IDs. Verify an owner device
can connect and a non-owner device cannot reach port 22. Recheck the host
fingerprint and access after a pod replacement.

The [configuration](../../../../apps/selfhosted/forgejo/config/app.ini)
defaults new repositories to private and leaves Actions out of the default
units. Enable it per repository after reviewing workflows. Package visibility
follows the [owner profile](https://forgejo.org/docs/latest/user/packages/#access-restrictions).
Confirm it before any push. Test clean owner, anonymous and authenticated
non-owner pulls as described in the [runner checks](forgejo-runner.md).
Keep the runner held until the private HTTPS and isolated restore checks pass.

## Storage, updates and failure handling

The single claim holds SQLite and its WAL, Git objects, SSH identity, LFS,
attachments, packages, logs and artifacts. Monitor space before imports
and image pushes. Artifact expiration does not remove package versions.
The [database init](../../../../apps/selfhosted/forgejo/scripts/check.php)
mounts the stopped claim read-only. It copies SQLite, WAL and rollback
journal to fresh bounded scratch, rebuilds the WAL index and checks integrity,
critical tables and columns, including access, runner and content records,
and both migration versions. A missing table stops startup before Forgejo
can recreate it empty. These checks cannot detect missing rows. Explicit
`absent` for both probe inputs skips only the disposable secret test.
Production supplies no credentials to this init container. The drill checks
the independent identity first and supplies only the decryption key to PHP.
Only fresh enrollment on an empty claim omits database admission.

Both the server and [verifier](../../../../apps/selfhosted/forgejo/recovery/verifier.pod.yaml)
database init containers request 4 GiB of ephemeral storage. Each uses a
dedicated 4 GiB disk-backed `emptyDir` and clears only its SQLite files
before copying and on exit. An interrupted init can retry from scratch.
The database size plus twice the combined WAL and rollback journal sizes
plus 256 MiB must fit both the volume limit and available disk space.
The second journal allowance covers replay and the margin covers the WAL
index and filesystem overhead. Check this bound before imports and restores.
If it fails, keep Forgejo stopped and review node capacity, both manifests
and the checker together. Preserve the source database and journals intact.

The [server container](../../../../apps/selfhosted/forgejo/values.yaml)
uses [container-level restart policy](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#individual-container-restart-policy-and-rules)
so the Deployment replaces the Pod on exit and reruns the init check.
Verify that behavior on the target cluster before rollout.
The [startup script](../../../../apps/selfhosted/forgejo/scripts/start.sh)
stages credentials in memory, verifies the database header, repository
store, identity and SSH key and only then launches Forgejo. A missing or
incorrect server identity input stops startup. Investigate the named field, binding, key
versions and independent record. Never delete or regenerate the record to
clear a failure. Coordinate [rotation](../../operations/secrets-maintenance.md#forgejo-server-enrollment)
on stopped data and preserve previous versions.

Keep the [normal Renovate strategy](renovate-operator.md). Patches and minor
updates can roll out automatically. A routine restore may lose writes since
the last usable scheduled snapshot. Verify both Velero schedules and the
offsite copy. Before a reviewed major upgrade, read the
[upgrade guide](https://forgejo.org/docs/latest/admin/upgrade/), keep the
candidate unmerged and verify a fresh stopped-server backup under hold.
Keep the server and verifier image pins and shared schema check in lockstep.
Run the candidate's rootless `forgejo migrate` on a disposable empty database
and rehearse on a stopped copy. If the schema changes, review the exact
incoming and migrated version pairs, tables and required columns together. Admit
only tested upgrade inputs and remove transitional allowances after migration.
Retest WAL-only changes, unsupported newer versions and unchanged source
hashes. Preserve the original enrollment version and identity record across
upgrades. Record the running image separately with each backup.
Use a new PR from the held revision to start the reviewed release privately.
Check data and health before reopening access. An automated rollback may
fail if the database is newer. Never override the schema check. Restore a
compatible release or [the matching data and keys](../../operations/velero-recovery.md#resume-forgejo).

## Recovery rehearsal

On 27 December 2026 the [runner hold](https://github.com/edgard/home-ops/pull/691)
preceded the [server hold](https://github.com/edgard/home-ops/pull/693).
Two reconciliations at each stage confirmed the workloads stayed stopped.
The claim, PV and CSI handle were unchanged. The stopped backup contained
one matching archived PVC and completed CSI upload. We restarted 17.0.5
[on loopback](https://github.com/edgard/home-ops/pull/694) with the original
keys and checked the owner registration before restoring
[client access and monitoring](https://github.com/edgard/home-ops/pull/695).
The [runner](https://github.com/edgard/home-ops/pull/696) resumed last.
An HTTPS push tested secret decryption, Docker and a cache handoff between
two jobs.

Two [isolated restores](../../operations/velero-recovery.md#recover-forgejo)
of earlier backups passed identity, SQLite, private clone, Git integrity,
ref and LFS checks. The older copy refused a mismatched key before startup.
With the recorded keys it recovered the issue, attachment and encrypted
secret. The later copy passed after the fixture was removed. These tests
used separate volumes. Production retained its original data.

For each scheduled backup compare the archived claim UID and DataUpload
snapshot ID with the live records. Confirm the [verified B2 generation](../../operations/velero-recovery.md#select-a-verified-b2-generation)
was captured after the backup finished. A successful mirror can reuse an
older frozen snapshot. Record the selected generation with the recovery
point and independent key record outside Git.

## Upgrade rehearsal

A disposable rootless installation upgraded from 16.0.7 to 17.0.4 and
then to 17.0.5. The patch rollout required no separate hold. After
migration, 16.0.7 refused to start. SQLite integrity, the 45 migration
records and the installation identity survived rejection. Returning to
17.0.5 on the migrated database and using 16.0.7 on the original stopped
copy both passed private clone, tag and Git integrity checks.

Backup rejection cases used synthetic archive records. The alert test
replayed the observed failed probes through the uptime rule. Five failed
samples fired it and two successes cleared it. Keep the [live stopped
backup check](../../operations/velero-recovery.md#hold-and-replace-production-data)
as a separate step for each major release.

## Sources

- [Chart](../../../../apps/selfhosted/forgejo/app.yaml), [server values](../../../../apps/selfhosted/forgejo/values.yaml) and [bootstrap files](../../../../apps/selfhosted/forgejo/manifests/forgejo-bootstrap.configmap.jsonnet)
- [Claim](../../../../apps/selfhosted/forgejo/manifests/forgejo.persistentvolumeclaim.yaml), [ExternalSecret](../../../../apps/selfhosted/forgejo/manifests/forgejo-credentials.externalsecret.yaml) and [operator helper](../../../../apps/selfhosted/forgejo/operator/enroll.py)
- [Forgejo configuration reference](https://forgejo.org/docs/latest/admin/config-cheat-sheet/) for signing keys, storage and private access

## Related pages

[Runner](forgejo-runner.md) · [Secrets](../../operations/secrets-maintenance.md) · [Recovery](../../operations/velero-recovery.md) · [Networking](../../architecture/networking.md)
