# Backup checks

Purpose: maintain the workstation repository and verify that scheduled backups include the expected data.
Status: current. Reviewed against: `5b437562` and this revision.

## Workstation enrollment and maintenance

The workstation jobs use the private backup store and the `backup_workstations` 1Password item. The application opens only the `workstations/` prefix. Its stable `maintenance@homelab` identity owns that repository. The maintenance job applies the global daily and monthly retention policy, expires snapshots across all source identities, and runs full maintenance with Kopia’s default safety settings. It fails if the repository cannot be opened or ownership has changed.

Create the workstation repository **once** on a newly provisioned, intentionally empty primary with `kubectl -n backup-system create job kopia-first-init --from=cronjob/kopia-init`. Inspect the Job’s logs and completion before enrolling any machine. The initialization CronJob stays suspended. Kopia refuses creation if it finds an existing object in the prefix. After primary loss, rehydrate the existing replica and verify its original recovery points before enabling writers or maintenance. Retrying a failed initialization that already created repository objects requires using the maintenance job to finish policy setup. [Kopia’s create-time check](https://github.com/kopia/kopia/blob/v0.23.1/cli/command_repository_create.go#L92-L109)

Set `backup_workstations/expected_sources` to a JSON array containing the exact source identities from the enrolled machines, for example `["documents@mac-host:/Users/example/Documents", "documents@win-host:C:\\Users\\example\\Documents"]`. Keep the roster aligned with the active workstations and their current Documents paths. The coverage job reads this private field separately from the connection credentials. It opens the local repository read-only and requires a complete snapshot at most two days old for every listed identity. Another machine’s successful backup cannot satisfy that requirement.

## Kubernetes coverage and alerts

`velero-coverage` checks every retained backup from the two appdata schedules, including manually named runs created from either template. It reads each schedule's configured time zone, eligible days and TTL, starting at its actual enrollment. Each due slot needs a controller-named backup. A later success or manually named backup leaves an earlier missed slot visible. A new schedule has no obligation before its first due slot. A scheduled run has six hours from its due slot to complete, including any delay before it starts. Manually named runs have six hours from creation. The archived completion timestamp must meet that deadline. A gap stays visible for the affected retention window.

The local Velero catalog preserves the original Backup and claim UIDs across cluster rebuilds. The checker reads the small `velero-backup.json` and Kubernetes metadata archives through the Velero prefix credential. It compares eligible archived PVCs to completed DataUploads and their Kopia snapshot handles. It checks surviving eligible PVCs that existed before that backup against the archive and cross-checks each remaining live DataUpload. The archive retains evidence for a claim that has since been deleted. Data for file restoration stays in Velero’s Kopia repositories. [Velero object layout](https://github.com/velero-io/velero/blob/v1.19.0/pkg/persistence/object_store_layout.go)

The `Backup overdue` alert monitors the coverage jobs, maintenance and the nightly B2 mirror. The daily workstation check fails if an enrolled source has never produced a snapshot. Grafana evaluates the alert every minute. It fires after an enabled job has gone more than 30 hours without success and stayed overdue for 15 minutes. Until the first success, Grafana measures from CronJob creation. After that, the [mirror](backup-store.md) also needs a verified source snapshot no more than 30 hours old. A missing or future snapshot timestamp also counts as overdue while Node Exporter is reachable. Read the failed Job’s logs to find the affected backup, claim or workstation. These jobs check the local catalog. Independent restores from B2 exercise the replica and its credentials.

## Sources

Edit the [programs](../../../../apps/backup-system/backup-checks/scripts) listed in
[the ConfigMap](../../../../apps/backup-system/backup-checks/manifests/backup-checks.configmap.jsonnet). Run
`task generate:check` to verify the imports.

- [Application metadata](../../../../apps/backup-system/backup-checks/app.yaml) and [jobs, schedules and access](../../../../apps/backup-system/backup-checks/values.yaml)
- [Repository and coverage checks](../../../../apps/backup-system/backup-checks/manifests/backup-checks.configmap.jsonnet)
- [Credential mapping](../../../../apps/backup-system/backup-checks/manifests/backup-workstations.externalsecret.yaml) and [workstation roster](../../../../apps/backup-system/backup-checks/manifests/backup-workstation-sources.externalsecret.yaml)
- [Velero schedules](../../../../apps/backup-system/velero/values.yaml) and [backup alert](../../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.jsonnet)

## Related pages

- [Backup and recovery](../../architecture/backup-recovery.md)
