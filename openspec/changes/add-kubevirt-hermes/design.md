# Design

## Context

See proposal.md — Why. Constraints that shape the approach:

- Single Talos node (`homelab`, Ryzen 9 3900X, 24 threads); no Docker or
  containerd user namespaces for guest runtimes. Memory is the binding
  constraint, shared with ZFS ARC.
- `dpool/k8s` is HDD-backed; `zfs-appdata` (zfs-localpv 2.11) is the default
  class and already has a working `velero-zfs` VolumeSnapshotClass.
- Delivery is Argo CD ApplicationSet over per-app `app.yaml` + `values.yaml` +
  `manifests/` directories; secrets follow ExternalSecrets + 1Password.
- Networking: pod network for egress, envoy Gateway + internal DNS for
  ingress, Multus `multus-lan-bridge` NAD available but not required here.
- Strata is reachable at `http://192.168.1.210:47832/v1` (plain HTTP, LAN).

## Goals / Non-Goals

**Goals:**

- KubeVirt platform installed via the repository's GitOps pattern, versioned
  and upgradable like other apps.
- One Hermes VM with deterministic provisioning, internal UI access, and
  backup coverage on day one.
- Sizing and network path that keep node stability unchanged when the VM is
  active.

**Non-Goals:**

- High availability or VM live migration (single node; impossible anyway).
- Running inference locally; no GPU, no local model fallback.
- Joining the guest to the tailnet or giving it a LAN IP.
- Tuning ZFS ARC or restructuring `dpool`.
- Windows or non-Linux guests.

## Decisions

### 1. KubeVirt via pinned upstream release manifests

Follow the existing app pattern: `apps/platform-system/kubevirt/` with an
`app.yaml` and `manifests/` carrying the official KubeVirt and CDI deployment
YAMLs from a pinned release. There is no maintained first-party Helm chart for
KubeVirt (upstream recommends the release manifests; the only charts found are
low-trust third parties), so this app is manifest-only — which the
ApplicationSet change in decision 4a enables. bjw-s `app-template` is not a fit
for the platform install either: its `rawResources` escape hatch would carry a
~1 MB operator+CRD values.yaml with worse upgrade diffs than replacing release
YAMLs. Version pinning lives in Git like
every other app; upgrades are manifest changes reviewed as their own change.
Alternatives: a third-party community chart (supply-chain risk, unmaintained
forks) or the KubeVirt operator-repo tooling (out of pattern). Placement under
`platform-system` matches the repo's grouping: `kube-system` holds cluster
plumbing the cluster depends on (CNI, CSI, DNS), while `platform-system` holds
capabilities workloads consume (ingress, secrets, observability). KubeVirt is
the latter: the cluster is healthy without it, and guests are workloads
consuming a capability. The `onepassword-store` also admits `platform-system`
but not `kube-system`, which matters if any future component needs credentials.
The release manifests deploy into the `kubevirt` and `cdi` namespaces they
create, so both are added to the `platform-system` AppProject destinations.
Repo validation treats chartless apps as carrying no `values.yaml` and skips
their chart render.

### 2. Guest disk as a DataVolume on `zfs-appdata`

The Hermes disk is a CDI DataVolume on `zfs-appdata`, so guest state lives in
a managed ZFS filesystem under `dpool/k8s` and inherits the existing
`velero-zfs` snapshot pipeline. Alternatives: hostPath/local PV (no snapshot
integration, escapes managed storage) or a dedicated `dpool` dataset (new
backup and recovery surface for no benefit). The base image is imported once
as a CDI DataVolume from a pinned Ubuntu LTS cloud image; the VM disk clones
or boots from it.

### 3. Networking: pod network + Service + Gateway HTTPRoute

The guest attaches to the default pod network. The Webapp listens on
`webapp.port` (default 9120); the guest binds `0.0.0.0` and sets
`webapp.public_url` to `https://hermes.edgard.org`. That engages the gateway's
sign-in gate—every browser request and WebSocket must authenticate—so the
guest bootstrap configures a Webapp Authentication provider (password or
OIDC) and the UI is never unauthenticated on the LAN. The port is exposed via
a `Service` and an `HTTPRoute` for `hermes.edgard.org` on the existing
`*.edgard.org` Gateway listeners, with TLS terminated at the Gateway using the
existing wildcard certificate. Verified safe as "internal": external-dns
publishes HTTPRoute records only to the UniFi webhook (LAN DNS), not to
Cloudflare, so the hostname resolves for LAN and Tailscale-routed clients
without a public record. Alternatives rejected: `multus-lan-bridge` LAN IP
(bypasses the GitOps ingress pattern, hand-managed addresses) and in-guest
Tailscale (Strata is LAN-reachable; Telegram is egress; no membership needed).

### 4. Secrets via the established ExternalSecrets pattern

The hermes app lives at `apps/selfhosted/hermes/`, so its Application lands
in the `selfhosted` namespace, which the `onepassword-store` ClusterSecretStore
already admits — no store change. Credentials follow the repository
convention: one 1Password item per credential in the Homelab vault with a
concealed `value` field, consumed by an
`hermes-credentials.externalsecret.yaml` ExternalSecret (`refreshInterval:
6h`, `secretStoreRef: onepassword-store`, `creationPolicy: Owner`) with
remoteRefs `hermes_telegram_token/value` and `hermes_strata_api_key/value`.
The synced Secret reaches the guest through a KubeVirt secret volume, keeping
secrets out of Git and out of the disk image while staying declarative.
Alternative: cloud-init user-data (would commit secrets or need a bespoke
fetch path) — rejected.

### 4a. Manifest-only app support in the apps ApplicationSet

Every existing app ships a Helm chart, and the `apps` ApplicationSet template
requires a `chart:` block (`missingkey=error`). The KubeVirt platform app is
the first manifest-only app; the hermes VM app instead follows the repository's
bjw-s `app-template` convention (decision 4b). Extend
`argocd/appsets/apps.appset.yaml` so the Helm chart source is emitted only when
`app.yaml` declares a chart, keeping every existing app's rendering unchanged.
This change must land before the KubeVirt platform app. Alternative: wrapping
the workloads in a no-op chart — rejected as an anti-pattern that obscures what
the app actually deploys.

### 4b. The hermes VM app uses the bjw-s app-template chart

Repository convention: every app has a chart, and apps without an upstream
chart wrap bjw-s `app-template` (v5.4.0, the same pin as the other 31 apps).
The hermes app follows suit: its `values.yaml` declares the root `DataVolume`
(pinned Ubuntu LTS cloud image), the `VirtualMachineInstance`, its `Service`,
and its `HTTPRoute` as `rawResources` — the chart has no VirtualMachine class,
and its `service`/`route` classes target controller pods, not VMI pods. The
ExternalSecret stays in `manifests/` per the karakeep pattern (no app uses the
chart's `externalSecrets` feature). The chart prefixes resource names with the
release name, so identifiers and cross-references must be set accordingly.
Alternative: a manifest-only hermes app — rejected to stay with the convention;
the ApplicationSet extension is needed for the KubeVirt platform app regardless.

Guest resource validation: kubeconform hard-fails kinds without a schema, and
the VMI/DataVolume CRDs are created dynamically by the operators — not
committed upstream at pinned tags and absent from CRDs-catalog. Repo
validation's kubeconform skip list is extended for `VirtualMachineInstance`
and `DataVolume`; the API server still rejects malformed specs on apply, and
the platform proof (task 3.1) boots a real guest. The KubeVirt and CDI custom
resources are not skipped: repo validation exports strict kubeconform schemas
from the vendored CRDs, so the platform CRs are schema-validated like any
other manifest.

### 5. Resource budget: 4 vCPU, 6 GiB, ~40 GiB disk to start

The VMI declares fixed guest resources: `spec.domain.cpu: 4` and
`spec.domain.memory: 6Gi`, which the virt-launcher pod requests from the node,
so the reservation is visible to scheduling and capacity checks. 6 GiB guest
memory is the starting budget on a node whose free RAM must also cover ZFS ARC;
validate against observed usage and adjust within the same manifest. No
ballooning. Alternatives: ballooning/shared memory (unpredictable on a single
node) and hugepages (unnecessary complexity here).

### 6. Backup: existing appdata policy, stop-before-backup recommended

No new Velero machinery. Verified: the `velero-appdata-policy` volume policies
match on storage class (`zfs-appdata`, Bound) rather than namespace or labels,
so the Hermes disk is covered automatically with `velero-zfs` snapshots. Only
confirm coverage in practice; the guest is crash-consistent-safe for snapshots,
but the documented operating procedure prefers a stopped guest for backups.

## Risks / Trade-offs

- [Node memory pressure from guest + ARC] → fixed 6 GiB guest memory reserved
  by virt-launcher, keep the budget, verify no guest-induced evictions
  (`kubectl top`, node conditions) after a week of real use; shrink before
  growing anything else.
- [Slow guest I/O on HDD] → accepted; the agent is idle between turns. If
  boot/IO is painful, the only real fix is different hardware, not config.
- [KubeVirt upgrade complexity (operator + CDI + running guests)] → pin
  manifest versions in Git, treat upgrades as their own change with a
  stopped-guest window; never auto-upgrade.
- [Strata endpoint down or LAN change] → the agent degrades visibly (spec);
  endpoint URL is configuration, not baked in.
- [Plain-HTTP Strata on the LAN] → accepted for homelab; the API key travels
  unencrypted within the LAN boundary. Not worth TLS termination for this.
- [CDI import of the base image consumes pool space twice] → pin one image
  version, delete stale import volumes when images are replaced.
- [Guest specs skip kubeconform] → the validation skip for VMI/DataVolume
  means schema typos in VM specs pass CI; the API server rejects malformed
  specs on apply and the platform proof boots a real guest.

## Migration Plan

1. Land the ApplicationSet chart-optional change, then install KubeVirt + CDI
   via Argo CD; verify CRDs, operator, and CDI readiness.
2. Prove the platform with a throwaway small VM on `zfs-appdata`: boot,
   snapshot, delete, restore. Remove the throwaway after verification.
3. Provision the Hermes VM: image DataVolume, disk clone, secret volume,
   Service + HTTPRoute, gateway process enabled.
4. Verify: Telegram round-trip, Webapp over the internal hostname, Strata
   answers, Velero backup and a test restore of the disk.
5. Rollback: remove the app directories; the platform and disk remain in
   `dpool/k8s` (retained-class behavior) until deliberately deleted.

## Open Questions

- Final guest image version and exact disk size after first observation.
- Whether the ApplicationSet chart-optional change should also be documented
  as a dedicated convention page (documentation shape only; the code change is
  the same).
- The exact hostname label (`hermes.edgard.org` is the natural choice under
  the existing wildcard; confirm no collision).
- Whether to adopt KubeVirt-native VM snapshots later, in addition to Velero
  disk backups.