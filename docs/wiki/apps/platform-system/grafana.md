# Grafana

Purpose: serve host, workload and uptime dashboards and evaluate alerts against VictoriaMetrics.
Status: current. Reviewed against: `f61a427b` and this revision.

Use the private Gateway route for Grafana. Git provisions the dashboards, data source and alerting configuration. The appdata volume holds SQLite and UI state across pod replacements. Velero protects that claim for pool recovery. Open [Service uptime](https://grafana.edgard.org/d/uptime/service-uptime) directly and sign in. Anonymous access and public dashboard sharing are disabled.

The [Grafana deployment](../../../../apps/platform-system/grafana/values.yaml)
enables SQLite write-ahead logging to reduce disk syncs. Committed changes
can still be in `grafana.db-wal` when [Velero](../backup-system/velero.md)
snapshots the volume. Restore the whole claim and follow the
[database checks](../../operations/velero-recovery.md#verify-and-release-writers)
before starting Grafana. [SQLite WAL](https://sqlite.org/wal.html#the_wal_file)
explains why the database and its log must stay together.

## Dashboards and notifications

Edit [dashboard JSON](../../../../apps/platform-system/grafana/dashboards)
and [alert provisioning](../../../../apps/platform-system/grafana/alerting) locally.
Run `task generate` to refresh the two inventories in the native rules file. Argo imports the files directly.

The [dashboard definitions](../../../../apps/platform-system/grafana/manifests/grafana-dashboards.configmap.jsonnet)
own the uptime, Talos and workload views. Keep the uptime dashboard UID and
its `target` variable stable so Telegram links open the affected target.
The [alert configuration](../../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.jsonnet)
provisions the rules and the `Telegram` contact point. Its sole receiver sends
firing and resolved messages through Telegram. Scrape and Argo CD coverage use inventories generated
from Git. The scrape rule notifies
on shared controller and kube-state-metrics outages, while dependent rules show
No Data. After a database restore, verify the rule UIDs before enabling notifications. See the
[recovery checks](../../operations/velero-recovery.md#verify-and-release-writers) and the
[monitoring runbook](../../architecture/uptime.md) for how to interpret the results.

The [Hermes rules](../../../../apps/platform-system/grafana/alerting/rules.yaml)
check verified source age under `hermes-export` separately from the capture
CronJob. Only `hermes-route` alerts on a failed or missing private Webapp
probe. It requires a successful scrape and probe within 90 seconds and
waits two minutes before firing. The [uptime dashboard](../../../../apps/platform-system/grafana/dashboards/uptime.json)
shows Unknown even before the first scrape and keeps showing results
during a hold. Fresh capture suspension pauses the Hermes route, guest
and capture alerts. See [workstation monitoring](../../architecture/uptime.md#hermes-workstation)
for missing suspension data and post-boot checks.

After [operator commissioning](../workstations/hermes.md#commission-automation-monitoring),
inspect query A in `hermes-health` for exactly one `hermes-automation` instance.
The shared threshold B fires after five minutes above 1, holds at 1 and
clears below 1. The [generic Telegram alert](../../../../apps/platform-system/grafana/alerting/notifications.yaml)
identifies the instance. Diagnose failures in Explore using the
[four signals](victoria-metrics.md#hermes-automation-signals).

## Credentials and access

The ExternalSecret requires the 1Password items `grafana_admin_user`,
`grafana_admin_password`, `telegram_bot_token` and `telegram_chat_id`.
Grafana reads the admin settings when it initializes SQLite. For rotation,
change the persisted admin account in Grafana and update its matching items in
the Homelab vault during the same window. Run `task secrets:refresh` and verify
the rotated login. Create named operator accounts in Grafana.
Their roles and credentials are stored in the Grafana database and included
in the backup of its appdata claim.

## Verify notification changes and restores

Grafana persists receivers in SQLite. Keep the Slack and Linear receiver UIDs in
[`deleteContactPoints`](../../../../apps/platform-system/grafana/alerting/notifications.yaml)
so provisioning removes them from restored databases. The Linear webhook shared
the Telegram contact point. Deleting that entire contact point would also break Telegram.

1. Before and after rollout, check the Grafana Application revision, sync and
   health, Deployment readiness and the database status at `GET /api/health`.
   Allow for a brief interruption while the single replica restarts.
2. Use read-only requests under `/api/v1/provisioning/` to compare
   `contact-points`, `templates`, `policies`, `mute-timings` and `alert-rules`
   with Git and the previous configuration. Verify the Telegram receiver UID,
   destination, template, resolved messages, grouping, repeat interval and
   No Data suppression. Compare equivalent durations in the same units.
   Keep responses and credentials private.
3. After reconciliation, confirm only Telegram remains on the contact point.
   Verify the relay container, volume, ConfigMap, ExternalSecret and its owned
   Secret are absent. Leave the upstream item and existing issues untouched.
   Render synthetic firing and resolved examples locally. Never send a contact
   point test. For a database restore, keep notification egress blocked until
   the [restore checks](../../operations/velero-recovery.md#verify-and-release-writers) pass.

## Roll back Linear retirement

A rollback resumes external issue writes. If authorized, verify that the
original vault item is available, then revert the removal through a reviewed
PR. Restore the ExternalSecret, ConfigMap, relay, mount and webhook together
and remove only the Linear deletion entry. After Argo CD syncs, check
Secret readiness, both containers and both integrations. Repeat the health,
routing and local rendering checks above.

## Sources

- [Application](../../../../apps/platform-system/grafana/app.yaml)
- [Helm values](../../../../apps/platform-system/grafana/values.yaml)
- [ExternalSecret](../../../../apps/platform-system/grafana/manifests/grafana-credentials.externalsecret.yaml)
- [Grafana file provisioning](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/#contact-points) documents receiver deletion by UID.

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
