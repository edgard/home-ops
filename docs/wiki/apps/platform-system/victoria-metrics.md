# VictoriaMetrics

Purpose: collect and store one year of metrics for Grafana.
Status: current. Reviewed against: `39b5ae71` and this revision.

One process discovers application probes from labeled Services, scrapes the explicit infrastructure targets and serves the private query API. The appdata claim retains samples across pod replacements. Recover the data from the verified Velero backup of its claim after pool loss. Authenticate kubelet scrapes with the dedicated service account and validate its serving certificate against the Kubernetes cluster CA mounted with that account.

The [flush interval](../../../../apps/platform-system/victoria-metrics/values.yaml)
reduces how often VictoriaMetrics writes buffered samples to disk. Scrapes
keep their existing cadence and queries can read in-memory samples. A crash
can lose unflushed samples, and a volume snapshot can omit them. Allow for
more than one interval of missing data. The [storage engine](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/v1.158.0/lib/storage/partition.go#L926-L977)
checks periodically and can defer a part until the next check if its
[flush deadline](https://github.com/VictoriaMetrics/VictoriaMetrics/blob/v1.158.0/lib/storage/partition.go#L723-L731)
has yet to pass.

The query and ingestion API is reachable on the cluster network. The deletion
and snapshot APIs each require a rotating projected token with a separate
audience. Only the VictoriaMetrics pod mounts these tokens. Ordinary scrapes
use a separate credential.

The private Argo CD controller scrape retains the application name, namespace,
sync status, health and latest operation phase for [GitOps alerts](../../architecture/uptime.md).

The [static uptime scrape](../../../../apps/platform-system/victoria-metrics/config/scrape.yaml)
sends the private Hermes URL to [Blackbox](blackbox-exporter.md) with
`hermes_401`. Check for one `up` and one `probe_success` series with
`job="uptime",group="apps",instance="hermes-route"`. The module is a probe
parameter. Keep this route out of generic Service discovery.

The [workstation check](../../architecture/uptime.md#hermes-workstation)
expects `home_ops_hermes_verified_export_timestamp_seconds` without labels
from the [capture job](../../../../apps/backup-system/backup-checks/scripts/hermes_capture.py)
after proof readback. It compares the source export time in UTC Unix seconds
with the guest boot report independently of CronJob metrics.

## Kubelet certificate trust

The [Talos patch](../../../../ansible/roles/talos/files/controlplane-patch.yaml)
enables serving-certificate rotation. The
[kubelet CSR approver](../kube-system/kubelet-csr-approver.md) validates requests
before Kubernetes signs them. The scrape trusts the mounted cluster CA and
checks the `homelab` server name; no per-restart CA pin is needed.

For `x509: certificate signed by unknown authority`, check the Talos rotation
setting, pending `kubernetes.io/kubelet-serving` CSRs and the approver's logs.
The default self-signed certificate is not trusted by this scrape. Follow the
[bootstrap runbook](../../architecture/talos-bootstrap.md#kubelet-serving-certificates)
to apply the rotation setting to an existing node. Do not disable verification.
Check `up{job="kubelet"} == 1` and fresh pod working-set memory after upgrades.

## Sources

- [Application](../../../../apps/platform-system/victoria-metrics/app.yaml)
- [Helm values](../../../../apps/platform-system/victoria-metrics/values.yaml)
- [Scrape trust and authentication](../../../../apps/platform-system/victoria-metrics/manifests/victoria-metrics-scrape.configmap.jsonnet)

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
- [Kubelet CSR approver](../kube-system/kubelet-csr-approver.md)
