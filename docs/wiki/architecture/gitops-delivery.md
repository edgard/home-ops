# GitOps delivery

Purpose: explain how a repository change becomes a cluster application.
Status: current. Reviewed against: `f0700333` and this revision.

Ansible installs foundational services and the Argo CD controller. The separate
handoff applies the root Application, which installs namespaces, projects, and
the `apps` ApplicationSet. That ApplicationSet reads each `apps/*/*/app.yaml`
on `master`, combines its chart with the matching values file and optional raw
manifests, and creates a child Application for each app. The children reconcile
independently after handoff. Changes reach the cluster through a merged PR.
The application directory source accepts YAML and `*.configmap.jsonnet` in
`manifests/`. Keep manifests directly in that directory. The recursive Argo
glob also matches nested files that the bootstrap inventory does not read.
[Discovery](../../../validation/sources.py) checks that the
[root Application](../../../argocd/root.app.yaml) targets the in-cluster
`argocd` namespace and selects exactly `argocd/namespaces`, `argocd/projects`
and `argocd/appsets` once each from this repository on `master`. Source order
can vary. Filters, extra sources and duplicate paths fail validation.
It checks the generator, release name, project, destination and sources against the
[local Helm render](../../../validation/helm.py). Keep the values reference
on the same checkout and use the app's own values file. Validation checks
both branches of the optional CRD source and rejects extra Helm overrides.
Keep category-level scripts outside application discovery. Nested manifests, links, stray Jsonnet and unsupported template branches fail validation.

Before replacing YAML, verify that every child has adopted the expanded
selector. Automated pruning can remove a ConfigMap if a child still selects
only YAML. When rolling back, restore the YAML resources and verify all
children before narrowing the selector.

Apps can declare Argo CD `ignoreDifferences` rules in their `app.yaml`.
The ApplicationSet copies that list to the generated Application only when
it contains rules. [Argo CD's app metadata](../../../apps/argocd/argocd/app.yaml)
uses this to let External Secrets manage fields on `argocd-secret`.
Validation checks that the template forwards the whole list exactly once
and omits the field for apps without rules. It checks both cases with and
without a separate CRD source.

The [KubeVirt child](../apps/kubevirt/kubevirt.md) uses server-side apply
for the large operator CRD. The operator manifests precede the
[KubeVirt resource](../../../apps/kubevirt/kubevirt/values.yaml) within
that child. Sync waves do not order other children. On a fresh cluster,
wait for the operator to install the VM APIs and webhooks before admitting
guests. Check for failed syncs after the ApplicationSet's bounded retries.

## First installation and recovery

Run `task platform:foundation` against the verified Talos node. It first installs
the [kubelet CSR approver](../apps/kube-system/kubelet-csr-approver.md) using the
same chart and values later owned by Argo CD. Before the first install, foundation
checks the chart metadata and values for [all six Helm releases and the separately rendered Gateway CRDs](../../../ansible/roles/platform/defaults/main.yml).
The storage and Multus phases apply their full manifest directories. The
External Secrets and Argo CD phases apply the store and repository credential
individually after their CRDs are ready. A fresh kubelet needs its initial
serving certificate before the storage observer's logs are available; that read
retries while issuance completes. The foundation then checks the
pool's four enrolled members, the actual shared filesystems and media root
permissions, then records the boot disk and pool GUID in the immutable
`kube-system/storage-identity` ConfigMap before starting the CSI driver. The
foundation verifies the mounted `dpool/media` and `dpool/backups` filesystems. It leaves the GitOps root absent during recovery.

Restore from Velero into fresh claims on the held cluster. Check the bound PV, actual CSI handle, OpenEBS volume, held native snapshot and restored contents before handoff. Supply the verified per-claim JSON evidence through `PLATFORM_RECOVERY_FILE`. The [recovery runbook](../operations/velero-recovery.md) describes the verification and data required. For an explicitly empty installation, use `PLATFORM_NEW_APPDATA=true task platform:claims` and the empty-site handoff path. Before creating any claim, preparation checks the local Velero catalog, snapshots and the complete native and Kubernetes storage inventory. On retry it accepts compatible pending claims created for this installation, and verifies the binding and empty contents of its already bound claims. If an interrupted consumer already selected a node for a pending claim, let provisioning settle and inspect the resulting binding before retrying. An unexplained retained PV, OpenEBS volume or dataset requires inspection. A read-only consumer triggers binding for the new claims. The handoff independently verifies all bound filesystems and their contents.

After restore, complete the [cold recovery steps](#forgejo-during-cold-recovery) below before running `PLATFORM_HANDOFF_CONFIRM=true task platform:handoff` with the recovery evidence. For an empty installation, run `PLATFORM_NEW_APPDATA=true PLATFORM_HANDOFF_CONFIRM=true task platform:handoff`. The exclusive lock is `kube-system/platform-storage-lock`. Full-cluster Velero restores acquire the same lock under the [cold-recovery lock procedure](../operations/velero-recovery.md#coordinate-cold-storage-operations). Handoff verifies the storage bindings and current owners before releasing the root Application. Keep merges paused from the start of first handoff until it completes. Immediately before creating the root, Ansible checks that remote `master` still names the revision whose storage it verified. The root and ApplicationSet then follow `master` independently.

Foundation, claim preparation and handoff require a clean tracked checkout matching authenticated remote `master`. Each operation reads application metadata, Helm values and raw manifests from a private export of the captured Git commit. Handoff checks that the root synced that commit, each expected child belongs to the observed ApplicationSet, and External Secrets delivered fresh target keys.

### Forgejo during cold recovery

Before first handoff of **restored** data, merge the
[runner withdrawal](../apps/selfhosted/forgejo-runner.md#operation-and-recovery)
and [server hold](../apps/selfhosted/forgejo.md#release-and-hold) on `master`.
Keep the server in `private` mode with its controller, Service, HTTPRoute and
both mail switches off. Move the SSH TCPRoute outside `manifests/`. Keep both
app descriptors, configuration, the Forgejo PVC, the six server key mappings
and the commissioned runner mapping. If mail credentials are unavailable,
[stage that mapping](../operations/secrets-maintenance.md#forgejo-mail).

**Freeze every writer to remote `master` before starting handoff.** Block
direct and force pushes, merges, merge queues, bots and administrator bypasses.
Drain pending writes and independently verify the full held commit ID. Record
it as the top-level string `frozen_master_sha` in the `PLATFORM_RECOVERY_FILE`
JSON. This field attests to the freeze for that revision. Keep the freeze in
force until handoff succeeds and you verify both holds. The storage lock
cannot stop Git writes. Argo can fetch a newer commit immediately after the
[remote check](../../../ansible/roles/platform/tasks/verify_remote_revision.yml).

Under the storage lock, [first release](../../../ansible/roles/platform/tasks/start_gitops.yml)
requires the recorded SHA to equal the captured commit and
[renders every selfhosted app](../../../ansible/roles/platform/files/forgejo_hold.py)
from that export. Both held charts must emit only their configuration.
Sibling apps must reuse a held chart pin. Their renders and raw manifests
must exclude Forgejo claim consumers, runner templates and registration
references. Unsupported sources or inconclusive renders block root creation.
The [writer checks](../../../ansible/roles/platform/tasks/first_release_idle.yml)
examine claimless runner pods and controller templates before inspection and
again after rendering. Even a scaled-down ReplicationController must have an
inspectable template.

After secret reconciliation, handoff rechecks the root, the
[values and manifest revisions](../../../ansible/roles/platform/filter_plugins/forgejo.py)
of every expected selfhosted child and remote `master` against the captured SHA.
These checks can detect drift after release. They cannot prevent or undo it.
If the freeze breaks or a check fails after root creation, keep writers frozen,
fence workloads and pollers, and investigate any access to restored data before
retrying. An empty installation or a matching existing root follows its own
checks without the cold-release attestation.

Keep both holds merged after handoff. Before starting restored code, fence
outbound traffic independently of route withdrawal. Follow the
[private recovery and revocation checks](../apps/selfhosted/forgejo-runner.md#recover-after-database-replacement)
before reopening access. Resume polling last.

### Retry handoff

After resolving any abandoned lock, check whether the root was created. If handoff stopped before creating the root, correct the reported problem and rerun with the verified storage evidence. Reconfirm the freeze and recorded SHA before each cold attempt. Once the root exists, workloads can already be running. Inspect the root, child Applications, and current storage bindings before retrying. Keep the same merged revision for the retry. If `master` advanced, review the intervening storage and workload changes before retrying from the new merged checkout. An existing-root retry cannot prove that the original cold handoff was safe.
The [agent workflow](../agent-workflow.md) covers changes and validation.

## Investigate orphan warnings

Use read-only access to the intended context. Capture UTC time, revision,
project, destination, reconciliation time and coverage, including applications
without warnings. Do not refresh, sync or prune during the observation.

```sh
kubectl --context admin@homelab -n argocd get applications -o json |
  jq -r '.items[] | [.metadata.name,.spec.project,.spec.destination.namespace,
    .status.reconciledAt, (.status.sync.revisions // [.status.sync.revision]),
    [.status.conditions[]? | select(.type=="OrphanedResourceWarning") | .message]] | @json'
```

1. Inspect orphan nodes in each affected Application's Argo resource tree
   using existing read access. In tree view, enable **Show Orphaned**,
   turn off **Group Nodes** and expand all child nodes. Grouping can hide
   individual identities and collapsed children can reduce visible counts.
   Restore the display preferences afterward. Retain all reporting
   Applications per object.
   Kubernetes Application status alone cannot confirm tree membership.
   If a separate Argo login is needed, use an existing authorized session
   and record the coverage gap until the tree is accessible.
   Namespace counts repeat across Applications. A covered observation with
   no warnings has zero findings. Missing access or stale status is a gap.
2. Compare with Application `status.resources`, Git, tracking IDs and owner
   UIDs. If the tree shows only kind, namespace and name, require a
   unique metadata match before assigning a group and UID. Record any
   ambiguity as unresolved. For metadata collection request Kubernetes
   `application/json;as=PartialObjectMetadataList;g=meta.k8s.io;v=v1` only.
   Never fall back to full Secret reads or log raw annotations. If the tree
   is unavailable, report only inferred candidates. Enumerate namespaced
   resources by preferred API version, omit Argo exclusions and built-in
   defaults (default ServiceAccount and kube-root-ca.crt), then follow owner
   UIDs from untracked top-level objects to dependents. Check cluster-scoped
   parents separately. Reconcile totals with warnings and report differences.
3. Group by API group, kind, namespace, name and UID. After normal
   reconciliation repeat the inventory. Treat changed UIDs as replacements.
   Distinguish controller output, missing Git ownership, stale candidates
   and unknowns. Record evidence, owner and next check for each group.
4. Keep warnings enabled. Bring adoption or removal to separate review with
   ordering, rollback and health checks. Before proposing any narrow project
   exception, list affected namespaces and show with offline examples that
   unrelated orphans stay visible. A warning alone never authorizes deletion.

## Sources

- [Platform bootstrap](../../../ansible/roles/platform/tasks/bootstrap.yml)
- [Claim preparation](../../../ansible/roles/platform/tasks/create_claims.yml)
- [Storage handoff checks](../../../ansible/roles/platform/tasks/verify_storage.yml)
- [Root handoff](../../../ansible/roles/platform/tasks/release_root.yml)
- [Root Application](../../../argocd/root.app.yaml)
- [Apps ApplicationSet](../../../argocd/appsets/apps.appset.yaml)
- [Application discovery](../../../validation/sources.py)

## Related pages

- [Talos bootstrap](talos-bootstrap.md)
- [Validation](validation.md)
- [App catalog](../index.md#applications)

Handoff and subsequent credential verification use separate elapsed-time
budgets. Polling stops when another delay and request no longer fit.
On failure inspect the reported stage and live root before retrying.
A timeout after release does not roll back running workloads.
