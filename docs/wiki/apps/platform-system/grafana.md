# Grafana

Purpose: serve host, workload and uptime dashboards and evaluate alerts against VictoriaMetrics.
Status: current. Reviewed against: `471fde54` and this revision.

Use the private Gateway route for Grafana. Git provisions the dashboards, data source and alerting configuration. The appdata volume holds SQLite and UI state across pod replacements. Velero protects that claim for pool recovery. Open [Service uptime](https://grafana.edgard.org/d/uptime/service-uptime) directly and sign in. Anonymous access and public dashboard sharing are disabled.

The [Grafana deployment](../../../../apps/platform-system/grafana/values.yaml)
enables SQLite write-ahead logging to reduce disk syncs. Committed changes
can still be in `grafana.db-wal` when [Velero](../backup-system/velero.md)
snapshots the volume. Restore the whole claim and follow the
[database checks](../../operations/velero-recovery.md#verify-and-release-writers)
before starting Grafana. [SQLite WAL](https://sqlite.org/wal.html#the_wal_file)
explains why the database and its log must stay together.

## Dashboards and notifications

Edit [dashboard JSON](../../../../apps/platform-system/grafana/dashboards),
[alert provisioning](../../../../apps/platform-system/grafana/alerting) and the
[Linear relay](../../../../apps/platform-system/grafana/scripts/relay.py) locally.
Run `task generate` to refresh the two inventories in the native rules file. Argo imports the files directly.

The [dashboard definitions](../../../../apps/platform-system/grafana/manifests/grafana-dashboards.configmap.jsonnet)
own the uptime, Talos and workload views. Keep the uptime dashboard UID and
its `target` variable stable so Telegram links open the affected target.
The [alert configuration](../../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.jsonnet)
provisions the rules and the `Telegram` contact point. Its Telegram and Linear
integrations deliver firing and resolved notifications. Scrape and Argo CD coverage use inventories generated
from Git. The scrape rule notifies
on shared controller and kube-state-metrics outages, while dependent rules show
No Data. After a database restore, verify the rule UIDs before enabling notifications. See the
[recovery checks](../../operations/velero-recovery.md#verify-and-release-writers) and the
[monitoring runbook](../../architecture/uptime.md) for how to interpret the results.

## Linear delivery and episode verification

The Grafana webhook sends one record per alert to a loopback-only relay in the
Grafana pod. The webhook sends one JSON record per line using an inline
template. Its test and delivery paths can both render that template. The
relay uses the separate `grafana-linear` Secret and the
`grafana_linear_api_key/password` field from the Homelab vault. The EDG key
needs permission to create and update its issues. Each rule UID, alert
fingerprint and UTC start time identifies one Homelab issue. Grafana firing
repeats reuse that issue ID. On recovery, the relay records Grafana's UTC end
time in the title and moves the original issue to Done in one update. It
preserves the description and discussion. Administrative closures (for
example, rule removal) leave it open for review.

For intake, match the fingerprint and start time against the Grafana
Alertmanager API (`/api/alertmanager/grafana/api/v2/alerts`). Check the
generator URL against the rule UID and confirm that the episode is still
firing. A resolved or missing episode requires review before taking action.
A contact-point test produces a synthetic TestAlert and must never trigger
remediation. Unknown rule UIDs require manual correlation. The relay excludes
raw URLs, labels, annotations, and metric values from the Linear payload.

## Credentials and access

The ExternalSecret requires the 1Password items `grafana_admin_user`,
`grafana_admin_password`, `telegram_bot_token` and `telegram_chat_id`.
Grafana reads the admin settings when it initializes SQLite. For rotation,
change the persisted admin account in Grafana and update its matching items in
the Homelab vault during the same window. Run `task secrets:refresh` and verify
the rotated login. Create named operator accounts in Grafana.
Their roles and credentials are stored in the Grafana database and included
in the backup of its appdata claim.

## Retired Slack receiver

Grafana persists provisioned receivers in SQLite. The alerting configuration
explicitly deletes `home-ops-slack` so database restores also remove the
retired integration. Under the `Telegram` contact point, verify the Telegram
and Linear integrations after a restore.

## Sources

- [Application](../../../../apps/platform-system/grafana/app.yaml)
- [Helm values](../../../../apps/platform-system/grafana/values.yaml)
- [ExternalSecret](../../../../apps/platform-system/grafana/manifests/grafana-credentials.externalsecret.yaml)
- [Grafana file provisioning](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/#contact-points) documents receiver deletion by UID.

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
