# KubeVirt

Purpose: run hardware-accelerated virtual machines on the Talos node.
Status: current. Reviewed against: `fc37b782` and this revision.

The KubeVirt resource is withdrawn for retirement. Keep the operator
running until its finalizer completes and the virtualization webhooks
have disappeared.

## Dependencies and removal

The [operator](../../../../apps/kubevirt/kubevirt/manifests/kubevirt-operator.yaml)
uses the privileged namespace. The release-specific guest schema gate
has been retired with its last consumer. Verify that there are no guests,
webhooks, API services or pending finalizers before removing the operator.
Keep the namespace and project until all operator resources are gone.
The operator has no application data or client routes.

## Sources

- [App metadata](../../../../apps/kubevirt/kubevirt/app.yaml)
- [Operator release manifests](../../../../apps/kubevirt/kubevirt/manifests/kubevirt-operator.yaml)
- [ApplicationSet](../../../../argocd/appsets/apps.appset.yaml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Validation](../../architecture/validation.md)
- [Tuppr](../platform-system/tuppr.md)
