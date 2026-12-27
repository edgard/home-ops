# KubeVirt

Purpose: run hardware-accelerated virtual machines on the Talos node.
Status: current. Reviewed against: `f86c8171` and this revision.

## Installation and ownership

The Argo root owns the privileged [namespace](../../../../argocd/namespaces/kubevirt.namespace.yaml)
and [project](../../../../argocd/projects/kubevirt.appproject.yaml). The app
installs the upstream operator, including the `KubeVirt` CRD, using server-side
apply. Its [Helm values](../../../../apps/kubevirt/kubevirt/values.yaml)
create one `KubeVirt` resource in the next sync wave. The operator installs
the VM APIs, webhooks, controllers and node handler. Keep those generated
resources out of GitOps. There is one operator replica and one infrastructure
replica on this single node. Software emulation is disabled.

## Networking and monitoring

There is no public route. The operator needs cluster-wide permissions and
the API server must be able to reach its admission webhooks. Check the
Argo child, then verify the installation independently.

```sh
kubectl --context admin@homelab -n kubevirt get kubevirt,pods
kubectl --context admin@homelab api-resources --api-group=kubevirt.io
kubectl --context admin@homelab get validatingwebhookconfigurations,mutatingwebhookconfigurations
kubectl --context admin@homelab describe node homelab
```

Require a deployed, available control plane, working admission and allocatable
`devices.kubevirt.io/kvm`, `devices.kubevirt.io/tun` and
`devices.kubevirt.io/vhost-net`. Prove hardware acceleration on a disposable
guest before attaching persistent disks. See the [Talos installation guide](https://docs.siderolabs.com/talos/v1.15/advanced-guides/install-kubevirt)
for host requirements.

## Storage, recovery and upgrades

The operator has no app-owned PVC. Reinstall it from Git and wait for the
APIs and webhooks before admitting guests. Guest disks have their own
[recovery procedure](../../operations/velero-recovery.md). There is no
second node for live migration.

Before upgrading Kubernetes or KubeVirt, repeat the [launcher admission drill](../../operations/hermes-launch.md#rehearse-on-disposable-disks)
on a disposable cluster. The [disk policy](../../../../apps/workstations/hermes/manifests/guard-validate.yaml)
depends on the controller's request identity, the controlling VMI and the
launcher mount layout. Verify that the restartable `guest-console-log` init
container has no disk access.

Before a planned operator upgrade, drain guest work and verify a recovery
point. Follow the [Hermes stop procedure](../workstations/hermes.md#stop-or-recover)
to keep the guest halted in Git through the upgrade. Restore its normal
run strategy afterwards and check the running launcher image. An
[operator upgrade](https://kubevirt.io/user-guide/cluster_admin/updating_and_deletion/)
can leave existing launchers on the previous release.

## Refresh the release

1. Check the [supported Kubernetes versions](https://kubevirt.io/user-guide/release_notes/)
   against the [Tuppr target](../../../../apps/platform-system/tuppr/manifests/tuppr-kubernetes.kubernetesupgrade.yaml).
   Verify the signed release tag and compare the upstream
   [operator asset](https://github.com/kubevirt/kubevirt/releases/tag/v1.10.0)
   with its GitHub release digest. For this import the original SHA-256 was
   `ad36ebf8aab206c538e1746e9ac295cb7ac473489dc27b99a6225a17915e9bf2`.
2. Compare the Namespace with the root copy and omit it from the operator
   file. Set the operator Deployment to one replica. Update the CR image tag.
3. Use the same tagged commit's [generated validation](https://github.com/kubevirt/kubevirt/blob/b0c8f3da95be1137d2285198b89a1e2323ec9278/pkg/virt-operator/resource/generate/components/validations_generated.go#L5706)
   for the [VM CRD](https://github.com/kubevirt/kubevirt/blob/b0c8f3da95be1137d2285198b89a1e2323ec9278/pkg/virt-operator/resource/generate/components/crds.go).
   Parse the `virtualmachine` entry as YAML, omit string descriptions and
   put it under the served v1 version's `schema` in the
   [validation-only input](../../../../validation/kubevirt-virtualmachine-v1.10.0.json).
   Write compact JSON with one trailing newline.
4. Update the [release checks](../../../../validation/kubevirt.py) together.
   The operator digest covers the parsed YAML documents in order, serialized
   with Python's `json.dumps(documents, sort_keys=True)`. The schema digest
   covers the exact file bytes. Run `task check` before merging.

## Sources

- [App metadata](../../../../apps/kubevirt/kubevirt/app.yaml)
- [Operator release manifests](../../../../apps/kubevirt/kubevirt/manifests/kubevirt-operator.yaml)
- [ApplicationSet](../../../../argocd/appsets/apps.appset.yaml)
- [Release and guest schema tests](../../../../validation/test_kubevirt.py)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Validation](../../architecture/validation.md)
- [Tuppr](../platform-system/tuppr.md)
