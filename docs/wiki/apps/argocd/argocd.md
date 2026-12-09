# Argo CD

Purpose: Argo CD reconciles the applications generated from repository metadata.
Status: current. Reviewed against: `6287438e` and this revision.

## Dependencies

Platform bootstrap installs Argo CD after its storage, networking, certificate,
and secret prerequisites. Its Helm chart creates the server HTTPRoute, so
foundation waits for the [Envoy Gateway CRDs](../platform-system/envoy-gateway-crds.md)
before installing that release.

## Data and recovery

Git holds the application definitions. Restore access to the repository and the operator-managed credentials during foundation.

## Networking and monitoring

The [app values](../../../../apps/argocd/argocd/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.
VictoriaMetrics scrapes the controller's private metrics Service for each
Application's sync, health and most recent operation phase. Grafana sends
alerts for persistent failures through its [provisioned contact point](../platform-system/grafana.md#dashboards-and-notifications). The coverage rule expects the
root Application and the Applications generated from Git. A missing child metric
can alert while the root still reports. During a controller-wide outage the scrape
rule owns the notification.

## Operational note

Foundation installs Argo CD and applies the `argocd-repo-credentials`
ExternalSecret so the controller can read Git. On a fresh cluster, handoff
verifies storage before creating the root Application. The root creates the
`apps` ApplicationSet, and the generated Argo CD Application reconciles
`argocd-credentials`, which supplies the admin password hash and modification
time. `task argo:sync` requests a hard refresh of all Applications, or one
selected with `app=<name>`. Argo CD's automated sync policy applies changes
from `master`.

## Sources

- [Foundation bootstrap](../../../../ansible/roles/platform/tasks/argocd.yml), [GitOps handoff](../../../../ansible/roles/platform/tasks/start_gitops.yml) and [application refresh](../../../../ansible/roles/argocd/tasks/refresh.yml)
- [App metadata](../../../../apps/argocd/argocd/app.yaml)
- [Helm values](../../../../apps/argocd/argocd/values.yaml)
- [Raw manifests](../../../../apps/argocd/argocd/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Networking](../../architecture/networking.md)
- [Validation architecture](../../decisions/validation-architecture.md)
