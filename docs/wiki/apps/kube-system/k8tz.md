# k8tz

Purpose: k8tz sets timezone behavior for workloads through an admission webhook.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

Its official Helm repository supplies the chart. The webhook certificate comes
from cert-manager, with raw manifests that wait for certificate prerequisites.

## Data and recovery

cert-manager provides the webhook certificate. The webhook has no appdata claim.

## Networking and monitoring

The Kubernetes API server calls the admission webhook through its cluster Service.

## Operational note

Argo CD installs k8tz once the operator releases the root Application. Its PreSync job waits for cert-manager, and kubelet pulls the k8tz image when the workload starts. The API server can admit Pods while the webhook is unavailable because its failure policy is `Ignore`.

## Sources

- [App metadata](../../../../apps/kube-system/k8tz/app.yaml)
- [Helm values](../../../../apps/kube-system/k8tz/values.yaml)
- [Raw manifests](../../../../apps/kube-system/k8tz/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Talos bootstrap](../../architecture/talos-bootstrap.md)
