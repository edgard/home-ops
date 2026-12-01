# Argo CD

Purpose: Argo CD reconciles the applications generated from repository metadata.
Status: current. Reviewed against: `dae123f8` and this revision.

## Dependencies

Platform bootstrap installs Argo CD after its storage, networking, certificate,
and secret prerequisites. Its Helm chart creates the server HTTPRoute, so
foundation waits for the [Envoy Gateway CRDs](../platform-system/envoy-gateway-crds.md)
before installing that release.

## Data and recovery

No app-owned PVC is declared in these values. Check chart defaults and raw manifests before treating the workload as stateless.

## Networking and monitoring

The [app values](../../../../apps/argocd/argocd/values.yaml) define the route hostname. The [shared frontend values](../../../../apps/frontend-values.yaml) select the Gateway listener and enable uptime probes. App values can override the probe URL.
VictoriaMetrics scrapes the controller's private metrics Service for each
Application's sync, health and most recent operation phase. Grafana sends
alerts for persistent failures through the existing Telegram contact point.

## Operational note

Its root Application and repository credential ExternalSecrets are part of the bootstrap path; changes to discovery need ApplicationSet validation.

## Sources

- [App metadata](../../../../apps/argocd/argocd/app.yaml)
- [Helm values](../../../../apps/argocd/argocd/values.yaml)
- [Raw manifests](../../../../apps/argocd/argocd/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Networking](../../architecture/networking.md)
- [Validation architecture](../../decisions/validation-architecture.md)
