# Grafana

Purpose: serve host, workload and uptime dashboards and evaluate alerts against VictoriaMetrics.
Status: current. Reviewed against: `7452e475` and this revision.

Use the private Gateway route for Grafana. Git provisions the dashboards, data source and alerting configuration. The appdata volume holds SQLite and UI state across pod replacements. Velero protects that claim for pool recovery. Grafana routes confirmed incidents and recoveries to Telegram. Open [Service uptime](https://grafana.edgard.org/d/uptime/service-uptime) directly and sign in. Anonymous access and public dashboard sharing are disabled.

## Dashboards and notifications

The [dashboard definitions](../../../../apps/platform-system/grafana/manifests/grafana-dashboards.configmap.yaml)
own the uptime, Talos and workload views. Keep the uptime dashboard UID and
its `target` variable stable so Telegram links open the affected target.
The [alert configuration](../../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.yaml)
provisions the rules, Telegram contact point and message format. Scrape and
Argo CD coverage use inventories generated from Git. The scrape rule notifies
on shared controller and kube-state-metrics outages, while dependent rules show
No Data. After a database restore, verify the rule UIDs before enabling notifications. See the
[recovery checks](../../operations/velero-recovery.md#verify-and-release-writers) and the
[monitoring runbook](../../architecture/uptime.md) for how to interpret the results.

## Credentials and access

The ExternalSecret requires the 1Password items `grafana_admin_user`,
`grafana_admin_password`, `telegram_bot_token` and `telegram_chat_id`.
Grafana reads the admin settings when it initializes SQLite. For rotation,
change the persisted admin account in Grafana and update its matching items in
the Homelab vault during the same window. Run `task secrets:refresh` and verify
the rotated login. Create named operator accounts in Grafana.
Their roles and credentials are stored in the Grafana database and included
in the backup of its appdata claim.

## Sources

- [Application](../../../../apps/platform-system/grafana/app.yaml)
- [Helm values](../../../../apps/platform-system/grafana/values.yaml)

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
