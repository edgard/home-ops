# Uptime and cluster monitoring

Purpose: operate the in-cluster Grafana dashboards, probes and production alerts.
Status: current. Reviewed against: `2b9972ee` and this revision.

Grafana owns Telegram notifications and hosts the [Service uptime](https://grafana.edgard.org/d/uptime/service-uptime) dashboard. All three dashboards require sign-in. Monitoring and notification delivery depend on the single
node and working internet access.

## Inspect monitoring

VictoriaMetrics asks Blackbox Exporter to probe configured targets every
minute. It discovers application probes from opted-in Services. Storage
readiness, external DNS and IPv4 ICMP checks use explicit targets.
Inspect `probe_success{job="uptime"}` by instance for target health and
`up` for scrape health. The rules count consecutive probe results and
separately detect a loss of samples.

Grafana also watches GitOps and backup delivery. An application that stays
out of sync, unhealthy, or in a failed or errored sync operation for 15 minutes
raises an alert named for the application. Open the application in Argo CD
and inspect its health, sync result and operation message. A deliberately
suspended application is exempt. The controller metrics scrape checks for
the root Application and allows initial enrollment and an intentional
controller scale-down during a restore.

For a backup alert, inspect the named CronJob, its latest Job and its
`lastSuccessfulTime`. The rule covers missed schedules, deleted jobs and
jobs that have never succeeded. It grants newly created jobs their first
schedule window, and skips suspended jobs. Daily backups have a 30-hour
window and the weekly remote restore drill has eight days. The weekly Restic
integrity alert uses the completion time recorded after prune and Restic's
metadata and sampled pack verification.
When adding or renaming a backup CronJob, update the expected namespace, name
and interval in the [Grafana rules](../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.yaml).
See the [backup runbook](../operations/restic-backup-restore.md#offsite-copy-and-retention).

Each monitored application's web Service declares its probe URL. Its standard
`app.kubernetes.io/instance` label supplies the stable name used by Grafana. Use the routed HTTPS hostname and health path
so Blackbox exercises DNS, TLS and the Gateway from inside the cluster.
The `monitoring.edgard.org/uptime` label opts the Service in. VictoriaMetrics
uses list/watch access to Services in `argocd`, `home-automation`, `media` and
`selfhosted`. Place the `monitoring.edgard.org/probe-url` annotation on the
frontend Service with a port named `http`. For an app-template web frontend,
set `frontend: true` in its app descriptor. The [shared values](../../../apps/frontend-values.yaml)
set the Service label and derive its probe URL from the route hostname.
[CrossWatch](../../../apps/media/crosswatch/values.yaml) overrides the URL to append its health path.
Use a unique, stable release label. Confirm that the rendered URL matches
the HTTPRoute and that the application appears once in the collector's
`/api/v1/targets` under the `uptime-apps` scrape pool, with `job="uptime"`.

The uptime dashboard lists affected targets first. Select a target name to
open its probe history. Failed HTTP checks show the response code or
“No response” when the probe received none. Filter by group to compare latency. A failed probe means the check ran and
failed. Unknown means the result is missing or stale. Telegram waits for
confirmation before reporting a service failure or recovery, so its state
can briefly differ from the latest probe.

For a storage readiness alert, open the target history and check the
[storage maintenance workload](../apps/kube-system/storage-maintenance.md).
Its readiness depends on pool checks, SMART health and scheduled maintenance.
Use the Talos dashboard to check pool state and free space alongside CPU and
available RAM. The bridge and its physical interfaces can carry the same
traffic, so compare their rates separately.

Use the workloads dashboard to find deployments short of available replicas
and pods with recent restarts. Filter by namespace to compare CPU and memory
with `kubectl top pods -n <namespace>` over a similar sampling interval.
The kubelet supplies resource usage and kube-state-metrics supplies workload
state. The Kubernetes resource metrics API still depends on metrics-server.
CPU and memory collection require a cluster-signed kubelet serving certificate.
For a failed kubelet scrape with a certificate error, check the
[CSR approver](../apps/kube-system/kubelet-csr-approver.md) and
[Talos rotation setting](talos-bootstrap.md#kubelet-serving-certificates).

After seven days including a backup cycle, record the monitoring pods' CPU
and working sets, active series, ingestion rate, and actual bytes used on the
metrics filesystem. Use the observed daily growth to project 13 months,
allowing for VictoriaMetrics' monthly partitions and compaction. If the
projection exceeds 80% of the PVC capacity, expand the claim in Git. Disk allocation and initial resource requests are sizing inputs,
not measurements. [VictoriaMetrics retention](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#retention)

A Service with no ready pods remains discoverable and Blackbox keeps probing
its routed URL. Deleting the Service or removing its opt-in label withdraws
the target. Its old label set ages out of missing-scrape detection after
one hour. Review the Service metadata with each route change.
Grafana groups notifications by instance and repeats an ongoing incident after
five days.

## Verify changes and recover

Verify a controlled target fires after five failed checks, stays firing through
an isolated success and resolves after two consecutive successes. Test missing
scrapes separately. Open the uptime dashboard in a signed-out session and verify that Grafana asks
for a login. Sign in and check that the uptime dashboard loads.

To restore Gatus following a cutover failure, revert the cutover PR. Check
Argo restores Gatus and its Telegram delivery, and that Grafana's
comparison mute returns. Reverting the entire cutover also re-enables public
sharing and restores the sharing Job. To keep dashboards private during
rollback, retain the disabled public dashboard setting and omit the Job.
Omit the retired Gatus route when restoring its alert checks.
Both monitoring appdata volumes persist across this rollback.

## Sources

- [VictoriaMetrics collection](../../../apps/platform-system/victoria-metrics)
- [Blackbox modules](../../../apps/platform-system/blackbox-exporter)
- [Grafana dashboards and alerting](../../../apps/platform-system/grafana)
- [Storage readiness](../../../apps/kube-system/storage-maintenance/values.yaml)

## Related pages

- [Local telemetry storage](storage.md#local-telemetry)
- [Networking](networking.md)
- [Gatus transition history](../decisions/gatus-transition.md)
