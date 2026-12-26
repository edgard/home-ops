# Uptime and cluster monitoring

Purpose: operate the in-cluster Grafana dashboards, probes and production alerts.
Status: current. Reviewed against: `9f9d77ed` and this revision.

Grafana sends notifications through [Telegram](../apps/platform-system/grafana.md#dashboards-and-notifications) and hosts the [Service uptime](https://grafana.edgard.org/d/uptime/service-uptime) dashboard. All three dashboards require sign-in. Monitoring and notification delivery depend on the single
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
raises an alert named for the application. Missing metrics for a Git-managed
Application also raise this alert while the controller reports the root Application. Open the application in Argo CD
and inspect its health, sync result and operation message. A deliberately
suspended application is exempt. The controller metrics scrape checks for
the root Application and allows initial enrollment and an intentional
controller scale-down during a restore. The scrape rule owns controller and
kube-state-metrics outage notifications. During those outages Grafana shows
No Data for dependent rules and suppresses their duplicate No Data notifications.
A fresh CronJob suspension report keeps that job quiet during maintenance.

For the B2 mirror, check both the last successful Job and the age of
`home_ops_b2_snapshot_timestamp_seconds`. A retry can publish older data.
Inspect the Node Exporter textfile collector if the value is missing.
During an exporter outage the scrape alert owns that failure. The backup
alert continues to check the Job age independently.

For a backup alert, inspect the relevant backup-system CronJob, its latest Job's status, logs and last successful execution. Check Velero's daily and monthly backup phases and per-claim DataUploads, the enrolled workstation sources and the external mirror receipt. See the [backup checks](../apps/backup-system/backup-checks.md), [mirror runbook](../apps/backup-system/backup-store.md) and [Grafana rules](../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.jsonnet).

### Hermes workstation

The [guest health timer](../../../ansible/roles/hermes_guest/files/hermes-health.timer)
runs independently of the gateway. Its [reporter](../../../ansible/roles/hermes_guest/files/hermes-health.sh)
posts boot time, loopback Webapp health and available-space ratios to the
cluster-only [VictoriaMetrics import endpoint](https://docs.victoriametrics.com/victoriametrics/url-examples/#api-v1-import-prometheus).
There is no guest metrics listener. These are self-reported operational
signals. For a missed sample, check `systemctl --user status hermes-health.timer`,
`journalctl --user -u hermes-health.service`, cluster DNS and the Service
from the guest. Compare VictoriaMetrics with `df -h / /srv/projects`,
`hermes-check-projects` and `hermes webapp --status`.

The [alerts](../../../apps/platform-system/grafana/alerting/rules.yaml)
check the two guest filesystems for missing, unwritable or low-space
mounts and the gateway for failure or missing data. Host checks use Node
Exporter for the XFS reserve on `/var` and the online state of `dpool`.
The free-space ratio measures allocated bytes only. Recalculate outstanding
sparse allocations and peak scratch before heavy work. A healthy sample
alone does not establish sufficient headroom.

Suspend only `backup-system/hermes-capture` for a planned hold and verify
fresh suspension data before stopping the guest. The host checks, B2 mirror
and other workstation coverage remain active. Missing guest metrics alone
never establish a hold. On return, resume the CronJob, check for a new
guest export and verify the CronJob reports a success after the latest
guest boot. A manual standalone Job does not update the CronJob's status.
Verify both the timestamp and the exact recovery point in the backup store.

### Application probes

Each monitored application's web Service declares its probe URL. Its standard
`app.kubernetes.io/instance` label supplies the stable name used by Grafana. Use the routed HTTPS hostname and health path
so Blackbox exercises DNS, TLS and the Gateway from inside the cluster.
The `monitoring.edgard.org/uptime` label opts the Service in. VictoriaMetrics
uses list/watch access to Services in `argocd`, `home-automation`, `media` and
`selfhosted`. Place the `monitoring.edgard.org/probe-url` annotation on the
frontend Service with a port named `http`. In app-template values reference
the route hostname and append the health path when needed.
[CrossWatch](../../../apps/media/crosswatch/values.yaml) shows the pattern.
Use a unique, stable release label. Confirm that the rendered URL matches
the HTTPRoute and that the application appears once in the collector's
`/api/v1/targets` under the `uptime-apps` scrape pool, with `job="uptime"`.

[Forgejo](../apps/selfhosted/forgejo.md) and its [runner](../apps/selfhosted/forgejo-runner.md)
remain in the Argo inventory during a hold. Only the enabled Forgejo Service
opts into Blackbox, at the routed `/api/healthz` endpoint. Run `task generate`
when changing Service availability and check for exactly one uptime target
after release and none during a hold. Confirm runner availability separately
by completing a disposable job.

The uptime dashboard lists affected targets first. Select a target name to
open its probe history. Failed HTTP checks show the response code or
“No response” when the probe received none. Filter by group to compare latency. A failed probe means the check ran and
failed. Unknown means the result is missing or stale. Grafana waits for
confirmation before reporting a service failure or recovery, so notifications
can briefly differ from the latest probe result.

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
the live target. The missing-scrape rule retains that identity while Git expects
it, even if it has never reported. After changing a declared target or adding
or removing an Application, run `python -m validation.alert_inventory` from the
repository environment and include the regenerated rule inventory in the change.
The offline check compares the embedded inventory with its configuration sources.
Review the Service metadata with each route change.
Grafana groups notifications by instance and repeats an ongoing incident after
five days.

## Verify changes and recover

Verify a controlled target fires after five failed checks, stays firing through
an isolated success and resolves after two consecutive successes. Test missing
scrapes separately. With the pinned VictoriaMetrics release's `vmalert-tool`
available locally, run `VMALERT_TOOL=/absolute/path/to/vmalert-tool task test -- validation/test_alert_coverage.py`
to evaluate the provisioned MetricsQL and pending windows against synthetic inputs.
CI installs the matching release and requires every scenario to run, including
controller loss, suspended applications and a stale last successful backup.
Open the uptime dashboard in a signed-out session and verify that Grafana asks
for a login. Sign in and check that the uptime dashboard loads.

For a bad monitoring configuration change, revert the affected change in Git
and verify that Argo CD reconciles it. If pool loss also destroyed monitoring
data, restore the Grafana and VictoriaMetrics claims from a verified Velero
backup. Before releasing writers, query a known metrics series from the
recovered period and check Grafana’s provisioned alert rule UIDs with
notification delivery blocked. Follow the [Velero recovery procedure](../operations/velero-recovery.md#verify-and-release-writers).

## Sources

- [VictoriaMetrics collection](../../../apps/platform-system/victoria-metrics)
- [Blackbox modules](../../../apps/platform-system/blackbox-exporter)
- [Grafana dashboards and alerting](../../../apps/platform-system/grafana)
- [Alert inventory generator](../../../validation/alert_inventory.py)
- [Storage readiness](../../../apps/kube-system/storage-maintenance/values.yaml)

## Related pages

- [Local telemetry storage](storage.md#local-telemetry)
- [Networking](networking.md)
- [Gatus transition history](../decisions/gatus-transition.md)
