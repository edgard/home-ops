# k8tz

Purpose: k8tz sets timezone behavior for workloads through an admission webhook.
Status: current. Reviewed against: `a1fd3d90` and this revision.

## Dependencies

Its official Helm repository supplies the chart. The webhook certificate comes
from cert-manager, with raw manifests that wait for certificate prerequisites.

## Data and recovery

No app-owned PVC is declared in these values. Check chart defaults and raw manifests before treating the workload as stateless.

## Networking and monitoring

No routed HTTP endpoint is declared in this app values file; inspect raw manifests and chart output for other exposure.

## Operational note

Argo CD installs k8tz once the operator releases the root Application. Its PreSync job waits for cert-manager, and kubelet pulls the k8tz image when the workload starts. The API server can admit Pods while the webhook is unavailable because its failure policy is `Ignore`.

## Sources

- [App metadata](../../../../apps/kube-system/k8tz/app.yaml)
- [Helm values](../../../../apps/kube-system/k8tz/values.yaml)
- [Raw manifests](../../../../apps/kube-system/k8tz/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Talos bootstrap](../../architecture/talos-bootstrap.md)
