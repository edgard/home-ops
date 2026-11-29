# kube-state-metrics

Purpose: publish Kubernetes workload status for Grafana through VictoriaMetrics.
Status: current. Reviewed against: `dae123f8` and this revision.

A read-only service account watches the workload resources selected in the values. This private exporter is stateless. Availability and restart counts come from the API. CPU and memory usage come from the kubelet resource endpoint.
The CronJob collector publishes creation, suspension and last-success values
for [backup freshness alerts](../../architecture/uptime.md).

## Sources

- [Application](../../../../apps/platform-system/kube-state-metrics/app.yaml)
- [Helm values](../../../../apps/platform-system/kube-state-metrics/values.yaml)

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
