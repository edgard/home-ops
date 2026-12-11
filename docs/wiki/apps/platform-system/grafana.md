# Grafana

Purpose: serve host, workload and uptime dashboards and evaluate alerts against VictoriaMetrics.
Status: current. Reviewed against: `6287438e` and this revision.

Use the private Gateway route for Grafana. Git provisions the dashboards, data source and alerting configuration. The appdata volume holds SQLite and UI state across pod replacements. Velero protects that claim for pool recovery. Open [Service uptime](https://grafana.edgard.org/d/uptime/service-uptime) directly and sign in. Anonymous access and public dashboard sharing are disabled.

## Dashboards and notifications

The [dashboard definitions](../../../../apps/platform-system/grafana/manifests/grafana-dashboards.configmap.yaml)
own the uptime, Talos and workload views. Keep the uptime dashboard UID and
its `target` variable stable so Telegram links open the affected target.
The [alert configuration](../../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.yaml)
provisions the rules and the `Telegram` contact point. Its Telegram, Slack and Linear
integrations deliver firing and resolved notifications. Slack uses its
default message format. Scrape and Argo CD coverage use inventories generated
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

## Slack webhook rollout and rollback

1. In Slack, enable Incoming Webhooks for the Grafana app and authorize a
   webhook for the private alerts channel. The installer needs to be
   a member of that channel. Store the URL in the concealed `value` field of
   the `grafana_slack_webhook` item in the `Homelab` vault.
2. Deploy the ExternalSecret mapping through Git first. After Argo CD syncs
   it, verify the `platform-system/grafana-credentials` ExternalSecret is Ready
   and its target Secret contains a nonempty `GRAFANA_SLACK_WEBHOOK_URL` key
   without displaying the value. This gives ESO time to deliver the key before
   the notification configuration can restart Grafana.
3. Deploy the Slack receiver through Git. Reloader restarts Grafana when its
   Secret or alert ConfigMap changes. Confirm the new rollout is Ready and
   both integrations appear under `Telegram` in Grafana. Verify both channels
   receive a firing and a resolved message from a controlled alert using the
   existing policy.

To roll back, remove the Slack receiver and add a `deleteContactPoints` entry
for `orgId: 1` and `uid: home-ops-slack` to `notifications.yaml` in the same Git
change. Grafana stores provisioned receivers in SQLite, so omitting the receiver
alone leaves it active. After sync and restart, verify `Telegram` lists only its
Telegram integration and still delivers alerts. Then remove the ExternalSecret
mapping and retire the Slack webhook. Keep the deletion entry until all Grafana
instances or restored databases that had the receiver have applied it.

## Sources

- [Application](../../../../apps/platform-system/grafana/app.yaml)
- [Helm values](../../../../apps/platform-system/grafana/values.yaml)
- [ExternalSecret](../../../../apps/platform-system/grafana/manifests/grafana-credentials.externalsecret.yaml)
- [Grafana file provisioning](https://grafana.com/docs/grafana/latest/alerting/set-up/provision-alerting-resources/file-provisioning/#contact-points) documents receiver deletion by UID.

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
