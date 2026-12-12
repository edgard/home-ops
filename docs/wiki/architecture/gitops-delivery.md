# GitOps delivery

Purpose: explain how a repository change becomes a cluster application.
Status: current. Reviewed against: `ea9268f6` and this revision.

Ansible installs foundational services and the Argo CD controller. The separate
handoff applies the root Application, which installs namespaces, projects, and
the `apps` ApplicationSet. That ApplicationSet reads each `apps/*/*/app.yaml`
on `master`, combines its chart with the matching values file and optional raw
manifests, and creates a child Application for each app. The children reconcile
independently after handoff. Changes reach the cluster through a merged PR.
The application directory source accepts YAML and `*.configmap.jsonnet` in
`manifests/`. Keep manifests directly in that directory. The recursive Argo
glob also matches nested files that the bootstrap inventory does not read.
Before replacing YAML, verify that every child has adopted the expanded
selector. Automated pruning can remove a ConfigMap if a child still selects
only YAML. When rolling back, restore the YAML resources and verify all
children before narrowing the selector.

Apps can declare Argo CD `ignoreDifferences` rules in their `app.yaml`.
The ApplicationSet copies that list to the generated Application only when
it contains rules. [Argo CD's app metadata](../../../apps/argocd/argocd/app.yaml)
uses this to let External Secrets manage fields on `argocd-secret`.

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

After restore, use `PLATFORM_HANDOFF_CONFIRM=true task platform:handoff` with the recovery evidence. For an empty installation, run `PLATFORM_NEW_APPDATA=true PLATFORM_HANDOFF_CONFIRM=true task platform:handoff`. The exclusive lock is `kube-system/platform-storage-lock`. Full-cluster Velero restores acquire the same lock under the [cold-recovery lock procedure](../operations/velero-recovery.md#coordinate-cold-storage-operations). Handoff verifies the storage bindings and current owners before releasing the root Application. Keep merges paused from the start of first handoff until it completes. Immediately before creating the root, Ansible checks that remote `master` still names the revision whose storage it verified. The root and ApplicationSet then follow `master` independently.

Foundation, claim preparation and handoff require a clean tracked checkout matching authenticated remote `master`. Each operation reads application metadata, Helm values and raw manifests from a private export of the captured Git commit. Handoff checks that the root synced that commit, each expected child belongs to the observed ApplicationSet, and External Secrets delivered fresh target keys.

After resolving any abandoned lock, check whether the root was created. If handoff stopped before creating the root, correct the reported problem and rerun with the original storage evidence. Once the root exists, workloads can already be running. Inspect the root, child Applications, and current storage bindings before retrying. Keep the same merged revision for the retry. If `master` advanced, review the intervening storage and workload changes before retrying from the new merged checkout.
The [agent workflow](../agent-workflow.md) covers changes and validation.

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
