# Wiki log

This is the chronological record of source ingests and substantive wiki
revisions. Ordinary questions and dependency bumps do not need entries.

## [2026-12-31] revision | Remove the virtualization operator

Withdraw the operator after custom resource finalization.
Keep the dedicated projects and namespaces until the last components
are gone. Check [GitOps convergence](architecture/gitops-delivery.md)
before removing those containers.

## [2026-12-31] revision | Withdraw the virtualization control plane

[Keep the operator](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/kubevirt/kubevirt.md) installed while it
finalizes the custom resource after guest removal.

## [2026-12-31] revision | Retire the private memory service

Remove the stopped application, database, dedicated credentials and
delivery configuration. Keep the shared namespace and preserve retained
volumes separately from [active application data](architecture/storage.md).

## [2026-12-31] revision | Stop the memory database

Stop [PostgreSQL](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md) after the API
worker has exited and before releasing the application claim.

## [2026-12-31] revision | Withdraw the memory API

[Hold the API and worker](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md) before
stopping PostgreSQL. Remove the route and probe in the same revision.

## [2026-12-31] revision | Retire the workstation environment

Retire the guest application, dedicated backup transfer, launch
checks, network attachment and monitoring. Keep the original media,
backup and application storage. [KubeVirt](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/kubevirt/kubevirt.md)
remains installed for controlled removal.

## [2026-12-31] revision | Remove the halted VM

Remove the [VM object](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md) before retiring
the dedicated launch checks, claim bindings and network configuration.

## [2026-12-31] revision | Halt the workstation

[Keep the virtual machine stopped](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md)
with both retained disks protected.

## [2026-12-31] revision | Withdraw workstation administration

[Revoke the guest binding](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md) and suspend
only the dedicated transfer before stopping the workstation.

## [2026-12-31] revision | Retire the private Git service and runner

Remove the held applications, their credential mappings and Git-only
recovery checks. Withdraw SSH from the [Gateway](apps/platform-system/envoy-gateway.md)
while preserving its web listeners and the shared LAN bridge.
The old volume remains subject to its retention policy.

## [2026-12-31] revision | Withdraw Git service during migration

[Hold the Git server](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#release-and-hold)
after moving clients. Keep the volume and enrollment while checking for
remaining writers. The shared web listeners continue to serve other apps.

## [2026-12-31] revision | Hold the source runner

[Stop polling](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md#operation-and-recovery)
during migration. Keep the Git server, its routes and storage available
for the final comparison.

## [2026-12-31] revision | Retire Hermes adaptive effort

Set high defaults for Hermes main chat, Codex CLI and Plan mode. Replaced
Jev enrollment with [owner-only cleanup](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#retire-adaptive-effort)
and [local key removal](architecture/secrets.md#workstation-sign-ins).
Auxiliary routing and effort behavior stay unchanged.

## [2026-12-31] revision | Hermes auxiliary effort

Fresh profiles keep free-only routing and leave auxiliary effort to Hermes
and its callers. Documented the [offline observation](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#independent-model-sessions)
and [optional removal and rollback](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#remove-legacy-auxiliary-effort-pins)
for existing profiles.

## [2026-12-31] revision | Hermes adaptive effort

Documented [bounded effort and owner migration](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#retire-adaptive-effort)
and the [optional scoring credential](architecture/secrets.md#workstation-sign-ins),
including text sharing, rotation and rollback.

## [2026-12-31] revision | Hindsight database capacity

Documented [Hindsight sizing](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md#database-capacity)
and [in-place appdata expansion](architecture/storage.md#appdata-expansion),
including snapshot usage and how to handle a stalled resize.

## [2026-12-30] revision | Hindsight LLM concurrency

Documented the [shared cap and idle rollout and rollback](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md#llm-concurrency).
The OpenSpec change `tune-hindsight-concurrency` raises the global limit to
five so up to four consolidation calls can run while Retain and Reflect
share the remaining slot.

## [2026-12-30] revision | Hindsight plan access

Documented the [provider handoff](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md#provider-handoff),
[exclusive login](operations/secrets-maintenance.md#hindsight) and
[DB-only recovery](operations/velero-recovery.md#recover-hindsight).

## [2026-12-29] revision | Hindsight models and CPU requests

Documented [stage selection and rollout](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md#provider-handoff),
shared quota costs, extraction failures, timeouts and the combined API and
PostgreSQL replacement with rollback to the previous settings.

## [2026-12-29] revision | Forgejo SSH clone URLs

Documented the [advertised LAN SSH alias](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#direct-lan-ssh),
host key checks and rollback of `SSH_DOMAIN` alone. HTTPS and the
[manual Gateway SSH path](architecture/networking.md#private-git-access)
for the owner off LAN stay on `git.edgard.org`.

## [2026-12-29] revision | Dedicated LAN SSH

Documented [separate LAN SSH addresses](architecture/networking.md#direct-lan-ssh),
primary-only recovery, [Forgejo ingress filtering](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#direct-lan-ssh),
guest filtering and private DNS with pinned client verification.

## [2026-12-29] revision | Hindsight shared OpenAI model

Retention, consolidation and reflection inherit `gpt-6-luna` without overrides.
Documented [brief API and embedded worker downtime](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md#provider-handoff),
read-only checks for rollout health, database and PVC identity and queue
progress, and rollback by PR to `gpt-4o-mini` alone.

## [2026-12-29] revision | Hindsight private routing

Updated [Hindsight access and verification](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md#access-and-verification)
for tenant-wide bank administration, token-free private endpoints, read-only
route checks and rollback to the previous allowlist.

## [2026-12-28] revision | Hindsight database access

Removed the API-only ingress policy and updated the
[PostgreSQL access checks](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md#access-and-verification)
to verify internal ClusterIP exposure and password authentication.

## [2026-12-28] revision | Hindsight personal memory

Added [private API access and acceptance](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/hindsight.md),
[credential rotation](operations/secrets-maintenance.md#hindsight) and
[isolated database recovery](operations/velero-recovery.md#recover-hindsight).
The [alert inventory](../../validation/alert_inventory.py) now includes
opted-in standalone Services for charts without Service metadata settings.

## [2026-12-28] revision | Hermes guest administration

Documented [passwordless sudo and withdrawal](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#provision-the-guest),
[credential exposure](architecture/secrets.md) and
[source trust during restore](apps/backup-system/backup-checks.md#hermes-ssd-export).
The locked password still requires independent console access for
[offline rescue](architecture/storage.md#workstation-disks) and
[launcher rehearsals](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/operations/hermes-launch.md#rehearse-on-disposable-disks).

## [2026-12-27] revision | Verify Forgejo and Hermes recovery before release

Updated [Forgejo recovery](operations/velero-recovery.md#recover-forgejo)
and [cold handoff](architecture/gitops-delivery.md#forgejo-during-cold-recovery)
for database checks, isolated startup and runner-last release. Revised
[disk admission and rescue](architecture/storage.md#workstation-disks),
[launcher checks](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/operations/hermes-launch.md) and [workstation enrollment](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md).
Documented [export and mirror evidence](apps/backup-system/backup-checks.md#hermes-ssd-export)
and [monitoring](architecture/uptime.md#hermes-workstation) separately from
live recovery acceptance.

## [2026-12-27] revision | Seed explicit Hermes approvals

Updated the [workstation defaults](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#owner-settings-and-plugins)
for noninteractive work. Profile recovery keeps these choices separate from
the decision to resume restored schedules.

## [2026-12-27] revision | Enable production Forgejo mail

Updated [production mail settings](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#outbound-mail)
and distinguished them from initial setup and recovery.

## [2026-12-27] revision | Plan default cluster administration for enrolled Hermes

Replaced the scoped access guidance with [Mac enrollment, renewal and withdrawal](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#cluster-operations).
Documented [same-user access, backup exclusions and operator-only tasks](architecture/secrets.md#hermes-cluster-access).

## [2026-12-27] revision | Permit scoped cluster operations from Hermes

Updated the [workstation runbook](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#cluster-operations)
to allow a dedicated Kubernetes identity for recurring operations, separate
from administrator credentials and guest enrollment.

## [2026-12-27] revision | Stage optional Forgejo mail

Added the mail ExternalSecret to the deployment manifests without enabling
SMTP or mounting its credentials. Documented [activation and delivery checks](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#outbound-mail),
[independent credential rotation](operations/secrets-maintenance.md#forgejo-mail)
and [mail-free recovery](operations/velero-recovery.md#recover-forgejo).

## [2026-12-27] revision | Align Hermes and guest Codex defaults

Documented [model inheritance and separate effort settings](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#independent-model-sessions)
for the workstation’s two ChatGPT logins.

## [2026-12-27] revision | Keep Chromium running during Hermes exports

Documented how the [guest export service](apps/backup-system/backup-checks.md#hermes-ssd-export)
skips the live desktop profile before Hermes opens its databases.

## [2026-12-27] revision | Make Hermes recovery portable

Documented the [vault inventory and SSH aliases](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#prepare-the-operator-mac),
[editable first-install defaults](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#owner-settings-and-plugins)
and [profile restoration](apps/backup-system/backup-checks.md#confirm-the-offsite-generation).

## [2026-12-27] revision | Use the project Python for Hermes recovery

Separated [generation selection and verification](apps/backup-system/backup-checks.md#confirm-the-offsite-generation)
and made the restore commands use the repository environment on the Mac.

## [2026-12-27] revision | Recover the Hermes workstation without cluster logs

Documented [Mac setup and owner preferences](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#prepare-the-operator-mac),
[disk replacement and rehearsals](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/operations/hermes-launch.md#replace-one-lost-disk),
[offline rescue](operations/velero-recovery.md#rescue-a-retained-hermes-os)
and [restoring the verification proof](apps/backup-system/backup-checks.md#confirm-the-offsite-generation)
from the existing workstation mirror.

## [2026-12-27] revision | Keep Nous access limited to Hermes sign-in

Documented [dashboard client enrollment](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#one-gateway-for-mac-and-phone),
[credential and plan-sharing checks](architecture/secrets.md#workstation-sign-ins)
and [profile restoration](apps/backup-system/backup-checks.md#confirm-the-offsite-generation)
without a Nous provider login.

## [2026-12-27] revision | Give the Hermes owner editable settings

Documented [first-run defaults and plugin management](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#owner-settings-and-plugins),
[sign-in checks](architecture/secrets.md#workstation-sign-ins),
[network settings](architecture/networking.md) and
[profile recovery](apps/backup-system/backup-checks.md#confirm-the-offsite-generation).

## [2026-12-27] revision | Verify Forgejo SSH on the LAN

Recorded the [LAN and Tailscale access paths](architecture/networking.md#private-git-access)
for HTTPS and SSH, the [LAN transfer checks](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md)
and the remaining cross-network tests.

## [2026-12-27] revision | Route Hermes through the private Gateway

Documented the shared [LAN and Tailscale address](architecture/networking.md),
[Nous callback change](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#one-gateway-for-mac-and-phone)
and [browser sign-in recovery](architecture/secrets.md#workstation-sign-ins).
SSH continues to use the guest's own name.

## [2026-12-27] revision | Verify the Hermes coding and sign-in workflows

Documented [private browser access](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#one-gateway-for-mac-and-phone),
[login recovery](architecture/secrets.md#workstation-sign-ins), shared worktrees
and how to stop and check both the gateway and desktop during upgrades.

## [2026-12-27] revision | Verify Forgejo recovery and scheduled backup coverage

Recorded the [live rehearsal](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#recovery-rehearsal),
isolated copy checks and how to associate the daily upload with a later
verified B2 generation. The offsite check and SSH client tests remain open.

## [2026-12-27] revision | Resume Forgejo Actions after the staged return

Restored the original [runner registration](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md#operation-and-recovery)
after [private checks and route verification](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#release-and-hold).
The database and keys were retained. No replacement registration was needed.

## [2026-12-27] revision | Restore Forgejo client routing and uptime checks

Restored the original [routes](architecture/networking.md#private-git-access)
and generated uptime expectation after private checks on the original claim.
Leave the [runner](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md) stopped until Git and
the owner registration pass verification.

## [2026-12-27] revision | Start Forgejo on loopback after the stopped backup

Enabled only the [server controller](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#release-and-hold)
on the original claim. Leave the client routes and runner off while checking
the installation, recovery samples and registration.

## [2026-12-27] revision | Withdraw Forgejo for a stopped backup

Held the [server](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md), [client routes](architecture/networking.md#private-git-access)
and [poller](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md). Preserve this revision for
the stopped backup and return through the private stage.

## [2026-12-27] revision | Pause Forgejo Actions before the stopped backup

Held the [runner](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md) with its registration
intact. Keep [Git](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md) available until the queue is
empty and the runner is absent across two reconciliations.

## [2026-12-27] revision | Sequence the Hermes desktop after clock sync

Documented the bounded [startup wait](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#share-the-screen)
and how to confirm that Hermes recognizes the display.

## [2026-12-27] revision | Start Hermes and its desktop automatically

Documented [automatic startup](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#automatic-startup),
the [private screen](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#share-the-screen) and
planned stops for [upgrades](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/kubevirt/kubevirt.md#storage-recovery-and-upgrades)
and [cold recovery](operations/velero-recovery.md#keep-workstation-storage-separate).

## [2026-12-27] revision | Verify the replacement runner and private packages

Recorded the [held replacement, cache and registry checks](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md#held-replacement-and-private-registry)
and clarified the [Gateway check](operations/velero-recovery.md#resume-forgejo)
during staged recovery.

## [2026-12-27] revision | Check user processes during Hermes recovery

Clarified the [isolated boot check](operations/velero-recovery.md#keep-workstation-storage-separate)
for a lingering user whose runtime directory exists while services are stopped.

## [2026-12-27] revision | Resume the Forgejo runner after two reconciliations

Released the [original registration](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md#operation-and-recovery)
after [private Git](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md) stayed available during
the runner hold. Added checks for a replacement pod and its cache.

## [2026-12-27] revision | Verify Forgejo recovery and runner isolation

Recorded [upgrade and rollback tests](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#upgrade-rehearsal),
[runner isolation and compatibility](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md#recovery-and-job-isolation-results)
and [registration recovery](operations/velero-recovery.md#resume-forgejo).
The tests used synthetic credentials for recovery and failure injection.

## [2026-12-26] revision | Hold Actions before Forgejo maintenance

Withdrew the [poller](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md) while retaining
its credential mapping. Clarified [cold handoff checks](operations/velero-recovery.md#hold-and-replace-production-data)
and [the two holds](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#release-and-hold).

## [2026-12-26] revision | Enroll the daily Hermes capture

Updated the [workstation procedure](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md),
[capture and credential checks](apps/backup-system/backup-checks.md#hermes-ssd-export)
and [backup architecture](architecture/backup-recovery.md#workstation-enrollment).
The projects disk remains outside backup coverage.

## [2026-12-26] revision | Restore the scheduled mirror

Added [post-run checks](apps/backup-system/backup-store.md#run-a-manual-mirror)
and [offline recovery checks](apps/backup-system/backup-checks.md#confirm-the-offsite-generation)
for the selected workstation export.

## [2026-12-26] revision | Verify Docker workflows on Talos

Recorded [amd64 runner checks](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md#kubernetes-checks-on-amd64)
for checkout, Docker builds, queueing, cleanup, resource use and the
private bridge needed by the exporter health probe.

## [2026-12-26] revision | Verify the Hermes transfer and recovery path

Documented the [SFTP host key selection](apps/backup-system/backup-checks.md#hermes-ssd-export)
and [manual B2 mirror](apps/backup-system/backup-store.md#run-a-manual-mirror)
with a bounded read-only recovery option.

## [2026-12-26] revision | Activate the Forgejo runner

Updated [private Git hosting](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md) and
[runner operation](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md) for a single owner
registration with two Linux labels and one Docker daemon.

## [2026-12-26] revision | Enroll the Forgejo runner

Documented [first registration](operations/secrets-maintenance.md#forgejo-runner-credentials)
and [credential delivery](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md#commission-the-runner)
with polling held. Separated [HTTPS commissioning](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#acceptance)
from later SSH enrollment.

## [2026-12-26] revision | Verify private Forgejo access

Recorded [checks for DNS and disabled signup](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md#acceptance)
after verifying both Gateway routes and the health probe.

## [2026-12-26] revision | Route private Forgejo traffic

Updated [Forgejo](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md) and [private Git access](architecture/networking.md#private-git-access)
for HTTPS, SSH and the routed health probe. The runner remains held.

## [2026-12-26] revision | Start Forgejo on loopback

Updated the [enrollment and private checks](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md)
for the first server start, including the idle pod admission check.
Client routes and Actions polling remain disabled.

## [2026-12-26] revision | Stage private Forgejo hosting and Actions

Documented [server enrollment](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo.md), [SSH routing](architecture/networking.md),
[credentials](operations/secrets-maintenance.md#forgejo-server-enrollment),
[monitoring](architecture/uptime.md), [isolated recovery](operations/velero-recovery.md#recover-forgejo)
and [trusted Docker jobs](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/selfhosted/forgejo-runner.md). Both controllers
start on hold pending operator verification.

## [2026-12-26] revision | Keep Ansible lint running during Galaxy outages

Documented the [CI fallback](architecture/validation.md) and its offline
check against the requested Ansible collections.

## [2026-12-26] revision | Verify guest networking and exports

Documented the [guest network profile](architecture/networking.md),
[private DNS checks](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#enroll-private-access)
and [archive checks](apps/backup-system/backup-checks.md#hermes-ssd-export)
at each recovery step.

## [2026-12-26] revision | Verify the pilot SSH fingerprint

Added [first-boot identity verification](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#provision-the-guest)
from the current launcher console when reconnecting after startup.

## [2026-12-26] revision | Preserve Debian boot partition IDs

Documented the [guest boot check](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#provision-the-guest)
after the first pilot stopped in initramfs looking for its original PARTUUID.

## [2026-12-26] revision | Begin the manual Hermes pilot

Recorded the [explicit start procedure](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md#pilot-operation)
and the required return to Halted for cold recovery.

## [2026-12-26] revision | Stage the Hermes workstation

Documented the [manual pilot](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/workstations/hermes.md), [launch
checks](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/operations/hermes-launch.md), private access, and [separate SSD
export](apps/backup-system/backup-checks.md#hermes-ssd-export).

## [2026-12-26] revision | Install KubeVirt

Documented [operator ownership and upgrades](https://github.com/edgard/home-ops/blob/b10c3833b21ff938f68112968b7d52a3f0baad6b/docs/wiki/apps/kubevirt/kubevirt.md)
and [VM compatibility checks](architecture/validation.md).

## [2026-12-26] revision | Protect workstation storage

Documented [separate disk ownership](architecture/storage.md#workstation-disks),
[cold recovery](operations/velero-recovery.md#keep-workstation-storage-separate)
and [teardown checks](architecture/talos-bootstrap.md#intentional-teardown).

## [2026-12-23] revision | Retry stale Renovate branches

Documented how [morning Renovate runs](apps/selfhosted/renovate-operator.md#operational-note)
give branches that fall behind `master` another chance to pass CI the same day.

## [2026-12-22] revision | Separate Renovate update schedules

Documented the [Monday lockfile window and routine update days](apps/selfhosted/renovate-operator.md#operational-note)
within the daily run.

## [2026-12-20] revision | Keep media sign-in on HTTPS

Documented the [trusted proxy range and redirect check](architecture/networking.md#media-sign-in)
for Radarr, Sonarr and Prowlarr.

## [2026-12-20] revision | Tighten access and recovery checks

Updated [router enrollment](apps/platform-system/tailscale-router.md),
[media sign-in](architecture/networking.md#media-sign-in),
[token rotation](operations/secrets-maintenance.md) and
[OpenTofu state recovery](architecture/terraform.md). Documented
[storage fencing](architecture/storage.md), [held snapshots](apps/kube-system/storage-maintenance.md)
and [backup freshness](apps/backup-system/backup-checks.md).

## [2026-12-19] revision | Retire Grafana delivery to Linear

The [Grafana runbook](apps/platform-system/grafana.md#verify-notification-changes-and-restores)
covers receiver removal on rollout and restore, Telegram verification and
rollback. The [uptime guide](architecture/uptime.md) and
[agent workflow](agent-workflow.md) now describe Telegram delivery alone.

## [2026-12-16] revision | Align Doop service credentials

[Doop](apps/selfhosted/doop.md#first-account-and-secrets) uses a named
Homelab Password item for each workload credential. The personal login
remains separate.

## [2026-12-16] revision | Add the private Doop canvas

[Doop](apps/selfhosted/doop.md) covers the verified source build, account
enrollment with signup closed, MCP access and recovery of PostgreSQL and
uploaded assets from the same claim.

## [2026-12-14] revision | Simplify Renovate and retire the Cloudflare ceiling

[Renovate](apps/selfhosted/renovate-operator.md) uses the committed provider
lock for registry selection and waits three days for Kubernetes and OpenTofu
CLI releases. The [Terraform root](architecture/terraform.md) now owns the
Cloudflare version pin after a clean plan with the fixed provider.

## [2026-12-14] revision | Apply standard update rules to the Envoy proxy

[Envoy proxy](apps/platform-system/envoy-gateway.md) patches and minor releases
join routine dependency updates. The Gateway and CRD charts retain joint review.

## [2026-12-14] revision | Use version tags for container images

[Renovate](apps/selfhosted/renovate-operator.md) tracks image versions.
[Tuppr](apps/platform-system/tuppr.md) follows the chart appVersion and
[Envoy Gateway](apps/platform-system/envoy-gateway.md) uses an explicit proxy tag.

## [2026-12-13] revision | Reduce monitoring writes and verify SQLite recovery

[VictoriaMetrics](apps/platform-system/victoria-metrics.md) describes the
durability trade-off of batching writes. [Grafana](apps/platform-system/grafana.md)
and the [recovery runbook](operations/velero-recovery.md) cover restoring
the SQLite database with its write-ahead log and checking a known record.

## [2026-12-12] revision | Verify root sources and difference rules

[GitOps delivery](architecture/gitops-delivery.md) and
[validation](architecture/validation.md) describe how local checks verify
the root source set and conditional forwarding of application difference rules.

## [2026-12-12] revision | Preserve checks under optimized Python

[Validation](architecture/validation.md) explains how deployment and
inventory checks handle optimized Python and how to assess the cost of
additional safeguards.

## [2026-12-12] revision | Check deployment inputs and report missing claims

[Validation](architecture/validation.md) and [GitOps delivery](architecture/gitops-delivery.md)
explain source selection, verifier mounts and Argo access.
[Storage](architecture/storage.md) covers missing claims at handoff.
The [agent workflow](agent-workflow.md) covers rebuilding an affected environment.

## [2026-12-12] revision | Validate workload inputs and investigate orphan warnings

[Validation](architecture/validation.md) describes required references and
independent media startup checks. [GitOps delivery](architecture/gitops-delivery.md)
covers discovery and read-only orphan triage. The [agent workflow](agent-workflow.md)
and [recovery runbook](operations/velero-recovery.md) cover renderer upgrades and
atomic publication of verified recovery files.

## [2026-12-12] revision | Render standalone ConfigMaps in Argo CD

[Validation](architecture/validation.md) describes native payloads and shared
scripts. [Recovery](operations/velero-recovery.md) explains how to prepare
selected ConfigMaps offline before starting Argo.

## [2026-12-12] revision | Prepare Argo directory selection for Jsonnet

[GitOps delivery](architecture/gitops-delivery.md) documents the compatibility
window for replacing standalone ConfigMaps and the safe rollback order.

## [2026-12-11] revision | Catalog planning records and current design evidence

The [source catalog](sources.md) lists the OpenSpec planning records as a source
area and adds the merged PRs that now explain the Envoy Gateway cutover, Tuppr
upgrades, 1Password secrets, Restic retirement and Grafana Linear delivery.
The [installer decision](decisions/talos-image-factory.md) no longer pins its
release evidence to one Talos tag; the target version stays in the control-plane
patch and the TalosUpgrade. Checked the app catalog, monitoring, storage,
recovery, secrets and validation pages against sources changed since their
reviewed commits; the remaining differences are dependency bumps that no page
copies.

## [2026-12-11] revision | Replace Grafana Slack delivery with Linear

The [Grafana runbook](https://github.com/edgard/home-ops/blob/0831801177dd442fd5b0916886247ec197ea8c95/docs/wiki/apps/platform-system/grafana.md#linear-delivery-and-episode-verification)
covers the incident lifecycle. Provisioning removes the retired Slack receiver
by UID on both rollout and restore.

## [2026-12-10] revision | Stage Grafana delivery to Linear

The [Grafana runbook](https://github.com/edgard/home-ops/blob/5d156bfeffc7e8d00d88f94b671392d55b5677d6/docs/wiki/apps/platform-system/grafana.md#linear-delivery-and-episode-verification)
documents episode correlation, closure of the original issue on confirmed
recovery, and the synthetic intake test during parallel delivery.

## [2026-12-09] revision | Deliver Grafana alerts to Slack

The [Grafana procedure](https://github.com/edgard/home-ops/blob/fbd0ddf0b513c306035b46d24804b96f986cd4d4/docs/wiki/apps/platform-system/grafana.md#slack-webhook-rollout-and-rollback)
documents the 1Password webhook, credential-first rollout and receiver deletion
in Grafana. The Slack integration shares the existing contact point and
notification policy with Telegram.

## [2026-12-08] revision | Detect missing alert input

The [monitoring guide](architecture/uptime.md) describes Git-derived target
and Application coverage, shared scrape outage ownership, and synthetic rule
verification.

## [2026-12-08] revision | Document OpenSpec wiki review

The [agent workflow](agent-workflow.md#openspec) connects OpenSpec planning to
the wiki and the pull request's **Wiki review** section.

## [2026-12-06] revision | Clarify application and route ownership

The [GitOps guide](architecture/gitops-delivery.md) describes independent child reconciliation. The [agent workflow](agent-workflow.md#argo-cd-sync-waves) identifies where resource sync waves apply. The [Gateway page](apps/platform-system/envoy-gateway.md) identifies listener policy as the owner of route attachment.

## [2026-12-05] revision | Check recovery and operator documentation

The [cold recovery runbook](operations/velero-recovery.md) now checks destinations under the storage lock and verifies the replacement backup store before writing to it. The [Talos runbook](architecture/talos-bootstrap.md), [Argo CD page](apps/argocd/argocd.md) and [Terraform guide](architecture/terraform.md) describe the merged operator commands. The review also updated [monitoring recovery](architecture/uptime.md), [LAN attachments](apps/kube-system/multus.md), [Paperless retrieval limits](operations/paperless-ai.md#native-index-and-answer-validation) and [validation coverage](architecture/validation.md).

December 6 follow-up: the [agent workflow](agent-workflow.md#build--test) now links to the validation commands. App pages identify their storage and network dependencies in place of generic instructions to inspect chart output.

## [2026-12-05] revision | Check empty-site storage before provisioning

[First installation](architecture/gitops-delivery.md#first-installation-and-recovery) now inspects partial preparation before creating claims. The [cold-recovery procedure](operations/velero-recovery.md#coordinate-cold-storage-operations) coordinates manual restores and handoff under the same lock and verifies the named native snapshot hold.

## [2026-12-05] revision | Separate Talos recovery from platform installation

[Cluster creation](architecture/talos-bootstrap.md) verifies the workstation checkout and finishes with a healthy control plane and kubeconfig. The [operator credential runbook](operations/secrets-maintenance.md) covers the separate Talos and platform phases. ZFS release stages only the verified policy from the live node.

## [2026-12-05] revision | Document cluster and workstation recovery

The [recovery procedure](operations/velero-recovery.md) rebuilds the control plane from Git, verifies restored Velero claims before releasing writers, and checks Grafana’s provisioned alert rules before enabling notifications. [Workstation enrollment](architecture/backup-recovery.md#workstation-enrollment) covers Kopia setup and coverage.

## [2026-12-05] revision | Verify committed platform inputs through first handoff

The [GitOps recovery procedure](architecture/gitops-delivery.md#first-installation-and-recovery) describes the captured Git inputs, the merge-free handoff window and recovery after root creation. The [ESO runbook](operations/secrets-maintenance.md#provision-eso-access) records which platform commands verify the Git credential and which require every workload field. The [k8tz deployment](apps/kube-system/k8tz.md) now pulls its image during GitOps startup.

On 2026-12-06, [platform foundation](architecture/gitops-delivery.md#first-installation-and-recovery) began deriving chart and values paths from each release’s namespace and name. Teardown uses the same ordered list.

## [2026-12-05] revision | Restore B2 mirror TLS trust

Documented how the [backup mirror](apps/backup-system/backup-store.md) supplies its transfer container with rclone’s packaged public CA bundle.

## [2026-12-05] revision | Add Velero and Kopia protection

Documented the local S3 store, verified B2 mirror, workstation repository and CSI data movement. The [recovery runbook](operations/velero-recovery.md) follows the bound CSI handle across a Velero restore.

On 2026-12-06, added [namespace enrollment](apps/backup-system/velero.md#enroll-an-application-namespace) checks for Velero coverage, the recovery writer fence and B2 repository identity.

## [2026-12-05] revision | Run operator OpenTofu commands directly

The [Terraform workflow](architecture/terraform.md) shows the default-workspace plan and applies a private plan through the scoped 1Password launcher.

December 6 follow-up: the [Terraform guide](architecture/terraform.md) records where OpenTofu enforces the DNS provider ceiling and when to lift it alongside the Renovate filter.

## [2026-12-05] revision | Update the 1Password operator runbook

Reviewed the [secrets architecture](architecture/secrets.md) and
[operator runbook](operations/secrets-maintenance.md) against the vault layout,
CLI scope files and ExternalSecret definitions. Corrected the ESO token location
in the [backup and recovery guide](architecture/backup-recovery.md) and documented
the checks for workload and OpenTofu credential rotations.

## [2026-12-05] revision | Share External Secrets release values

Foundation and GitOps now install the External Secrets chart with the same values.

## [2026-12-04] review | December semantic review

Reviewed the wiki's linked source changes through `bcbbe16f` and this revision.
Checked the 48 app definitions against the catalog and checked incoming links
to the wiki pages. Compared the VictoriaMetrics credentials and Renovate
dashboard setting with the corresponding app pages.

Updated the [secret architecture](architecture/secrets.md), [operator runbook](operations/secrets-maintenance.md)
and their bootstrap, recovery and application references for the 1Password SDK
and native CLI.

## [2026-12-03] revision | Protect VictoriaMetrics snapshot administration

VictoriaMetrics uses its own projected credential for snapshot administration.

## [2026-11-29] revision | Alert on Argo application state

Grafana sends Argo application alerts through the existing Telegram route.

## [2026-11-29] revision | Check cached Talos targets and simplify platform configuration

Documented the pre-apply check for all five generated Kubernetes image tags,
the ApplicationSet's optional ignore rules, and the two providers OpenTofu
uses for external infrastructure.

## [2026-11-29] revision | Run Renovate as one scheduled job

Replaced the single-repository operator with a native CronJob and gave
independent major upgrades separate reviews. Routine updates and paired
platform releases retain their existing policies.

## [2026-11-28] revision | Migrate Recyclarr to its v9 server

Updated the Recyclarr app page for the server API key, the move from
container cron to server settings, and the loopback API and management
listeners. November's semantic review is already recorded below.

## [2026-11-27] revision | Restore private access for Karakeep and Atuin

Reverted the Cloudflare rollout from PRs #544–546. Both services use their
original private Envoy routes through LAN or Tailscale.

## [2026-11-25] revision | Automate kubelet serving-certificate trust

Enabled Talos serving-certificate rotation and a scoped kubelet CSR approver.
VictoriaMetrics and metrics-server trust the mounted Kubernetes cluster CA,
replacing the temporary kubelet CA pin and the metrics-server verification
bypass. Documented initial migration, automatic renewal and diagnosis in the
bootstrap, monitoring and app pages. Added the approver to the index and a
small credential-scope check. Foundation installs the approver before reading
storage observer logs so a fresh node can obtain its first serving certificate.
November's semantic review is already recorded below.

## [2026-11-25] revision | Retire an unused selfhosted application

Removed the application definition, dedicated credential mapping and app page.
Documented checksum verification for retained data at the first GitOps handoff.
Updated the GitOps, storage, validation, index and source
explanations and removed retired application references from this log. Git history
retains the original records. November's semantic review is already recorded below.

## [2026-11-24] revision | Let Tuppr own Talos and Kubernetes upgrades

Added the Talos target beside Kubernetes and made bootstrap generation consume
both manifests. Removed both manual upgrade commands, their playbooks and
upgrade-only helpers, defaults and version overrides. Talos uses Tuppr's native
single-node behavior without custom backup or storage checks. Renovate groups
the target and Factory installer for patch updates as well as release changes;
patches and minors automerge, while major upgrades and downgrades need review.
Updated Tuppr operations, bootstrap, the installer
decision, Renovate, contributor and validation explanations. Reviewed README,
source catalog and recovery pages; their bootstrap and recovery links remain
accurate. November's semantic review is already recorded below.

## [2026-11-24] revision | Clean up implementation artifacts

The [agent workflow](agent-workflow.md#developer-loop) links the repository's
rule for temporary files. Gateway foundation no longer queries the retired
`gateway-api` Application.

## [2026-11-23] revision | Replace Istio and consolidate Gateway API ownership

The [gateway](apps/platform-system/envoy-gateway.md) manages the shared ingress
proxy. Its [CRD chart](apps/platform-system/envoy-gateway-crds.md) supplies the
standard Gateway API to both GitOps and foundation. Documented the direct LAN
listener, certificate ownership, and recovery checks.

## [2026-11-23] revision | Recover storage and kubelet monitoring

Refreshed the public kubelet CA after its self-signed serving chain changed.
The [VictoriaMetrics page](apps/platform-system/victoria-metrics.md) explains
upgrade checks, trust reload and the remaining manual renewal requirement.
The [storage maintenance page](apps/kube-system/storage-maintenance.md)
documents initializing the scheduled SMART job and distinguishing test
initiation from completed device self-tests.

## [2026-11-22] revision | Prefer energy efficiency on the Ryzen host

The [Talos runbook](architecture/talos-bootstrap.md#cpu-power-preference)
covers the CPU energy preference and how to verify or roll it back.

## [2026-11-22] revision | Retire the status hostname

The [monitoring runbook](architecture/uptime.md) points directly to the
authenticated Grafana uptime dashboard after removal of the redirect route.

## [2026-11-22] revision | Discover routed uptime probes from Services

VictoriaMetrics now discovers application URLs from their owning Services.
The [monitoring runbook](architecture/uptime.md) covers onboarding, target
withdrawal and verification. Infrastructure and external probes remain explicit.

## [2026-11-22] revision | Declare application uptime probes on Services

The application values now declare the intended routed URL and stable uptime
identity. The [monitoring runbook](architecture/uptime.md) describes the
metadata and scoped access used to discover these Services.

## [2026-11-22] revision | Triage service, host and workload health in Grafana

The [monitoring runbook](architecture/uptime.md) explains how to follow a
Telegram alert to the affected target, distinguish a failed check from missing
samples, and investigate host or workload pressure. The affected-target table
leads on mobile, and workload rankings identify individual deployments and pods.

## [2026-11-22] revision | Transfer uptime notifications and status

The [monitoring runbook](architecture/uptime.md) covers the Grafana status
redirect to the authenticated dashboard, disabled public sharing, Telegram delivery, and reverting the cutover to restore Gatus.

## [2026-11-22] revision | Retire the temporary telemetry storage class

[PR #521](https://github.com/edgard/home-ops/pull/521) moved both databases to
standard appdata with retained PVCs.

## [2026-11-22] revision | Document telemetry storage

The [storage architecture](architecture/storage.md#local-telemetry) describes the default class for telemetry.

## [2026-11-22] revision | Stage local Grafana monitoring

Documented [parallel probe comparison and cutover](architecture/uptime.md),
Talos host and workload metrics, and the [local telemetry storage class](architecture/storage.md#local-telemetry).

## [2026-11-21] revision | Consolidate operator setup and recovery entry points

The README links each install or recovery scenario to its procedure. The
[agent workflow](agent-workflow.md#local-setup) owns local tool setup, and
the root contributor rules link to the detailed review and testing policies.
The [networking page](architecture/networking.md#find-the-node-on-the-lan)
explains how to look up the node and which DNS server handles each name.

## [2026-11-21] revision | Serve shared datasets over SMB

Documented the file server in the existing selfhosted namespace, explicit ZFS mounts, LAN listener and
guest identity for Samba. Cold recovery also checks for direct pool writers.
The [Samba page](apps/selfhosted/samba.md) covers access and verification.

## [2026-11-21] revision | Coordinate manual upgrades

The [Tuppr page](apps/platform-system/tuppr.md) documents the committed
Kubernetes target and the suspension required for a manual upgrade.

## [2026-11-21] revision | Install Talos and provision OpenEBS appdata

Documented Talos pool enrollment and OpenEBS claim provisioning.
Renovate uses the published Talos installer-base tags
and the deployed Talos support matrix for Kubernetes proposals.
The original storage procedure is preserved in the
[previous repository revision](https://github.com/edgard/home-ops/tree/e0ffdb032870a9272c7abd691788e9b4e4b48ee1).

## [2026-11-21] revision | Start Paperless-GPT as its data owner

Documented how the GPT container uses the existing Paperless data ownership
on OpenEBS. Validation compares its rendered process identity with the user
and group configured for Paperless.

## [2026-11-21] revision | Render Renovate CRDs before its first job

Documented how the operator chart exposes its CRDs to Argo CD during a fresh
installation and how that affects later CRD ownership. Kubernetes validation
now checks the RenovateJob against the same chart schema.

## [2026-11-21] revision | Restore and verify appdata on Talos

Documented how migration exposes the held snapshot read-only for kubelet,
checks source SELinux labels, preserves destination labels and compares claim
contents and metadata. Handoff detaches the verified snapshot after the final
comparison. Subsequent checks verify every current app claim and its binding.

## [2026-11-21] revision | Install Gateway API before Argo CD

Documented how foundation installs the GitOps-owned standard bundle and waits
for HTTPRoute discovery before Helm creates the Argo CD server route.

## [2026-11-21] revision | Run appdata on bare-metal OpenEBS

Split foundation and GitOps handoff. Documented local dataset bindings,
snapshot-based claim migration, storage monitoring and bare-metal lifecycle checks. Added a headless rescue
USB route for capturing and reimaging an installed SSD over the LAN.
Updated the cutover to Talos 1.14, including the new configuration documents
and an unattended install selector tied to the SSD's stable path and serial.
Documented rescue with the HDDs attached, a guarded first Talos apply and
the verified four-partition discovery scope for subsequent boots.

## [2026-11-21] revision | Stage a cold TrueNAS migration

Added operator tasks and a runbook for preserving the source appdata, shared
datasets and original system disk before installing Talos on the same machine.

## [2026-11-14] revision | Simplify Renovate dependency discovery

Moved supported CI tool pins and the Talos bootstrap image to native discovery
and consolidated annotated pins into one regex manager. The ApplicationSet chart
inputs keep their own matcher. Updated the Renovate Operator and Talos installer
pages. November's semantic review is already recorded below.

## [2026-11-13] revision | Keep Helm image tags and digests together

Removed duplicate Renovate extraction for Helm values and documented combined
tag-and-digest image pins.

## [2026-11-09] revision | Focus Renovate manual review on operational changes

Enabled PR automerge for scheduled lockfile refreshes, digest pins, and major
updates to the CI actions and validation tools exercised by the Quality Gate.
Kept manual review for other majors and Gateway API updates, and made review
explicit for Kubernetes and Talos release-line changes and downgrades. Reviewed
the Renovate, validation, Terraform, Talos, Tuppr, and Gateway API explanations.
November's semantic review is already recorded below.

## [2026-11-08] revision | Record CrossWatch tracker data migration

Reviewed the non-major dependency update after the validation simplification.
Recorded CrossWatch's upstream automatic JSON-to-database migration, retained
JSON recovery copies, and changed internal snapshot defaults in its app page.
The config PVC and deployment wiring remain unchanged. Reviewed the Renovate,
validation, and Paperless explanations; existing compatibility restrictions
remain accurate. November's semantic review is already recorded below.

## [2026-11-08] revision | Retire simulated lifecycle validation

Removed permanent lifecycle/fake-API/fake-CLI simulations, parallel rendering
coordination, harness/installer tests, mutation matrices, and ordinary app
startup/probe/feature contracts. Native all-app Helm/schema/deprecation validation
remains required through a serial adapter; small offline checks retain the
credential, data, platform compatibility, schema-conversion, and wiki-link risks.
Adapters and test files share one validation directory. Runtime safeguards and
deployed configuration remain unchanged. CI Tests no longer installs operator
CLIs or Ansible collections. Contributor rules now distinguish extensive temporary
implementation verification from justified minimal permanent checks. Updated
related validation, secret, bootstrap, storage, uptime, and recovery explanations
and removed stale test links. November's semantic review is already recorded below.

## [2026-11-07] revision | Retire Sure

Removed the independent application definition, app-only tests and route monitoring.
Dedicated credentials and retained live storage are removed operationally. Existing
whole-appdata NAS snapshots remain under their normal seven-day retention by choice.
Shared OpenAI credentials, other applications and historical Git/wiki records remain.
Reviewed backup architecture, recovery runbook, application index and source catalog.

## [2026-11-07] revision | Explain Gateway API downgrade protection

Verified the vendored CRDs against the canonical upstream standard bundle and
documented its admission-policy downgrade boundary. A Git revert may initially
be rejected by the active bundle-version floor; plan the policy change explicitly
while preserving stored custom resources and coordinating GitOps. Reviewed Istio and networking explanations;
their existing controller and route contracts remain accurate. November's
semantic review is already recorded below.

## [2026-11-07] revision | Enable native AI in Sure

Wired Sure web and worker to the existing OpenAI credential with shared
model and request budgets. Documented native account/family switches and hosted
document retrieval. No additional services or backup framework are introduced.
Reviewed the app page against the versioned upstream provider implementation.

## [2026-11-07] revision | Preserve application contracts during major upgrades

Retained the compatible Gotenberg API major, updated to its final security
release, and constrained Renovate until Paperless's bundled conversion client
supports the replacement request fields. Explicitly disabled Unpackerr's new
default HTTP listener while retaining secret-backed Sonarr/Radarr configuration.
Added compatibility and rendered-listener regression checks; documented the
Paperless upgrade gate and Unpackerr's headless, nonpersistent configuration.
Reviewed Karakeep, networking, storage and validation explanations; they remain
accurate. November's semantic review is already recorded below.

## [2026-11-07] revision | Verify shell programs

Corrected Sure's temporary-directory startup and preserved shell programs as
literal YAML blocks. Executable command tests cover Redis launch and
failure cleanup. November's semantic
review is already recorded below. The Kubernetes target matches the running
patch version so the temporary downgrade-prevention suspension can be cleared
without scheduling node maintenance.

## [2026-11-07] review | November semantic review and standalone Sure

Compared the restored baseline explanations with current source metadata,
application values, NFS storage, ESO delivery, Gateway/Gatus routes and
validation contracts. The abandoned shared-service
architecture is absent. Existing application explanations still describe their
app-owned storage; no existing database migration is enabled.

Added Sure with its own PostgreSQL/Redis and native startup. Clarified k8tz's
official chart source and Tuppr's native suspension boundary for older restored version targets. Retained the
compatible Meilisearch engine so its existing datastore remains readable; no
index/data deletion is part of the rollback. Home Assistant also retains its
compatible release because its newer HTTP-settings storage format cannot be
opened by the older image. Reviewed secrets, storage,
networking, validation and uptime pages; their remaining contracts are accurate.

## [2026-10-27] revision | Bound Paperless cold starts and index recovery

Extended the main container startup-probe budget for cold AI initialization while
retaining readiness gating. Added a rendered-probe regression. Updated the AI
recovery procedure to drain native indexing tasks before a final manual refresh:
queued jobs carry earlier document snapshots and can replace newer index entries.
Separated persistence checks from freshness checks and retained source review of
generated document labels. October's semantic review is already recorded below.

## [2026-10-27] revision | Enable Paperless native AI and bounded enrichment

Enabled native AI generation and multilingual embeddings using the existing
credential and persistent data volume. Disabled GPT document-type generation,
preserved existing metadata, and enabled clean digital-page reuse. Documented the
saved custom-field and prompt setup, import/enrichment workflow boundaries,
provider canaries, failure recovery, conservative reference-link review, and native
chat/index limitations. Added configuration safeguards and the AI operations
procedure. Kept reference-link writes in review mode because the current upstream
lookup examines only one substring-match page. Reviewed storage, secrets, and backup/recovery explanations; their
existing claim-based contracts remain accurate. October's semantic review is
already recorded below.

Separated PDF/image OCR routing from all-document enrichment so converted Office
documents retain Tika's digital text instead of being unnecessarily re-OCRed.

The local gate also exposed a reverse-DNS dependency in the synthetic loopback
Kubernetes server. Bound its server name directly to the loopback address and
added a regression with reverse DNS unavailable; fixture startup no longer waits
on an external resolver. This changes test infrastructure, not cluster behavior.

## [2026-10-23] revision | Restore Karakeep startup after image upgrade

Restored the main container's `CHOWN` capability so its root s6 entrypoint can
adjust the newer image's `/run` ownership. Kept default capabilities dropped,
privilege escalation disabled, and the browser/search security profiles intact.
Extended the rendered-resource entrypoint contract to cover Karakeep and added
missing-capability regression cases. Updated the Karakeep operational note;
reviewed networking, uptime, and storage explanations, which remain accurate.
October's semantic review is already recorded below.

## [2026-10-18] revision | Repair Paperless GPT document processing

Bound OCR image rendering for the provider's image limits, configured the vision
temperature explicitly, selected a metadata model supported by the bundled
client, and removed the partial-document OCR page cap. Persisted GPT settings,
prompts, and history on the existing Paperless claim. Updated the Paperless page
with client compatibility, saved-setting precedence, original-file preservation,
and failed-document recovery. Reviewed storage and backup/recovery explanations;
their claim-based contracts remain accurate. October's semantic review is
already recorded below.

## [2026-10-17] revision | Standardize validation commands and CI

Separated formatting, static analysis, pytest, and the complete `task check`
gate. Replaced duplicate YAML formatting with yamlfmt, added Ruff and bundled
configuration schemas, and moved Python dependency setup to locked uv sync.
Tracked the root OpenTofu provider lock and preserved it through cleanup, with
read-only backendless validation and explicit OpenTofu registry maintenance.
CI now runs Format, Lint, and one complete Tests job behind Quality Gate, retaining
JUnit evidence. Reviewed contributor/wiki rules,
test guidance, validation architecture and decision, Terraform, secrets maintenance,
source catalog, and Renovate explanations. October's semantic review is already
recorded below.

## [2026-10-16] revision | Separate machine setup from operator workflows

Renamed the operator role to `cli_secrets`. Retired the local tool installer
and documented local installation through Chezmoi and Homebrew.

## [2026-10-15] revision | Parallelize every pytest invocation

Added global bounded work-stealing defaults for direct pytest, Task commands,
and CI. Resource isolation remains fixture-owned, with no test eligibility
lists or scheduling exceptions. The Kubernetes fixture shares one validated
render through a bounded file lock and atomically published private snapshot;
workers receive independent objects and initialization failures block reuse.
Updated the test guide, agent workflow, validation architecture, and decision
page. Regression scenarios cover cross-module consumers, native failures,
incomplete output, terminated initializers, child-process cleanup, and isolated
loopback APIs. October's semantic review is already recorded below.

## [2026-10-14] revision | Retire BentoPDF and MeTube

Removed both app definitions and their explicit Gatus targets, app pages, and
catalog links. Kept the shared-media ownership decision and its historical PR
evidence; its rule still applies to the remaining consumers. Reviewed GitOps
delivery, storage, and uptime explanations against their current sources.
ApplicationSet deletion cascades to app-owned resources; the NFS appdata class
retains MeTube's underlying state volume, while downloaded files remain on the
shared media claim. October's semantic review is already recorded below.

## [2026-10-13] revision | Migrate Istio chart hosting

The dependency PR review reproduced Istio chart-download failures during the
upstream GCP hosting retirement test. Moved both chart sources to Istio's official
GHCR replacement while retaining their versions. Set the image hub to the
official Docker Hub source for control-plane and Gateway proxy images, and added
a rendered contract that failed against the old hub. Updated both Istio
app pages with the upstream migration evidence and checked the networking and
validation explanations. Existing rendered pytest checks reproduced the failure
before the source change. October's semantic review is already recorded below.


## [2026-10-13] revision | Keep CI Python compatible with Ansible

Reviewed the three dependency PRs against the current pytest validation layout.
The non-major group changed CI Python without updating Task's interpreter and
selected a runtime outside pinned Ansible core's support range. Retained the
supported interpreter, bounded Renovate's Python updates, and added a repository
contract for the interpreter relationship and compatibility boundary. Updated
the Renovate Operator explanation; the validation and contributor pages remain
accurate. October's semantic review is already recorded below.

## [2026-10-12] revision | Unify validation under pytest and native tools

Replaced Conftest/Rego, configuration inventories, static operation catalogs,
nested test runners, and production test-mode branches with direct source
assertions and real role/Task scenarios. Native validators retain their specialized
checks. Kubernetes rendering now accepts a caller-owned private workspace; pytest
checks sources first, shares output once, and owns cleanup. CI and local commands
cover disjoint pytest subsets. Reviewed contributor guidance, validation/decision,
bootstrap, secrets, recovery, storage, uptime, source catalog, and related decisions.
October's semantic review is already recorded below. Earlier entries describe the
historical architectures superseded by this revision.

## [2026-10-12] revision | Separate repository policy from behavior fixtures

Moved static role safety, application wiring, credential ownership, Talos target
compatibility, validation wiring, and Gatus coverage decisions into their policy
layers. Validation roles collect inputs and invoke Conftest; native Git artifact
lint and disposable execution/parser/rollback/check-mode fixtures remain distinct.
Added a policy boundary guide and `lint:repository`, wired into full lint and the
Ansible CI job. Reviewed the contributor workflow, validation architecture and
decision, Talos installer, and uptime pages. The October
semantic review is already recorded below.

## [2026-10-12] revision | Harden Ansible operator conventions

Guarded pod exec tasks in check mode. Changed
Talos upgrade verification to compare the selected server's tag exactly, and
refactored role checks to verify behavior independently of task order. Reviewed
the recovery, bootstrap, validation and Renovate pages.

## [2026-09-30] ingest | Initial repository migration

Recorded the `2b1488a25dc2af9e6c4d35c0960cba3306b6ec7b` source baseline,
moved the agent guidance, and added architecture, decision,
and all current app pages from tracked files and relevant merged PRs. The source
catalog and Ansible structural check describe the maintained corpus.

## [2026-09-30] revision | Make wiki workflows default

Root agent instructions now start repository questions at the wiki index and
require wiki-impact review for substantive changes. The wiki rules spell out
query, ingest, and semantic review steps; the PR template records which pages
were checked. The first substantive PR in a calendar month owns a semantic
review when no review is logged that month. Routine version-only updates
remain free of prose churn.

## [2026-10-02] review | October semantic review and Renovate path repair

Compared the tracked wiki's source links and claims with source changes since
their reviewed commits, through `9b6b7afd758013ef4288ed68b10f088053661e07` and
the current repair. The intervening app, provider, and tool version updates do
not change the architecture, storage, routing, backup, or credential explanations.
Checked the app catalog and cross-references for orphan pages and missing topics.

The Talos role-defaults move left Renovate pointing at the former `vars` path,
so only the bootstrap installer was updated. Corrected that file pattern and
aligned the upgrade default with the patch, retaining the existing upgrade
contract that caught the mismatch. Reviewed all Renovate managers, dependency annotations,
package rules, and the Gateway API CRD update hook against current files.
Expanded the Renovate Operator and Talos installer pages and added dependency
maintenance to the source catalog. The audit also found that the intended
Terraform CLI exclusion covered only `.terraform-version` files, leaving the
manually managed OpenTofu `required_version` constraint eligible for Terraform
updates. Extended the exclusion to that dependency in Terraform configuration
while preserving provider and CI OpenTofu updates. No additional moved-path gaps
were found; unchanged pages retain their prior reviewed commits. Structural
validation remains separate from this review.

## [2026-10-11] revision | Pin the compatible Cloudflare provider

Added a Cloudflare provider compatibility pin and Renovate limit for a
query-parameter regression. An OpenTofu plan verified that the provider
change preserved managed resources.

- 2026-10-11: Revised Kubernetes validation to use served CRD schemas from pinned charts and tracked manifests before catalog fallback; retained strict field checks and added malformed, conflicting, and invalid-resource regression coverage.

## 2026-10-13 — Offline validation owned by pytest

Removed the remaining wiki and Kubernetes validation roles/playbooks. pytest
checks wiki sources directly and invokes Helm, served-schema export, kubeconform,
and Pluto in its own temporary workspace. Updated the validation architecture,
decision, contributor workflow, and test guide; operator runtime guards remain
in Ansible. Reviewed against `df530ab8f6edc603500f39fb634d6c404b64c636`.
