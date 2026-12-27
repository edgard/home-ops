# Backup checks

Purpose: maintain the workstation repository and verify that scheduled backups include the expected data.
Status: current. Reviewed against: `a5f6ec19` and this revision.

## Workstation enrollment and maintenance

The workstation jobs use the private backup store and the `backup_workstations` 1Password item. The application opens only the `workstations/` prefix. Its stable `maintenance@homelab` identity owns that repository. The maintenance job applies the global daily and monthly retention policy, expires snapshots across all source identities, and runs full maintenance with Kopia’s default safety settings. It fails if the repository cannot be opened or ownership has changed.

Create the workstation repository **once** on a newly provisioned, intentionally empty primary with `kubectl -n backup-system create job kopia-first-init --from=cronjob/kopia-init`. Inspect the Job’s logs and completion before enrolling any machine. The initialization CronJob stays suspended. Kopia refuses creation if it finds an existing object in the prefix. After primary loss, rehydrate the existing replica and verify its original recovery points before enabling writers or maintenance. Retrying a failed initialization that already created repository objects requires using the maintenance job to finish policy setup. [Kopia’s create-time check](https://github.com/kopia/kopia/blob/v0.23.1/cli/command_repository_create.go#L92-L109)

Set `backup_workstations/expected_sources` to a JSON array containing the exact source identities from the enrolled machines, for example `["documents@mac-host:/Users/example/Documents", "documents@win-host:C:\\Users\\example\\Documents"]`. Keep the roster aligned with the active workstations and their current Documents paths. The coverage job reads this private field separately from the connection credentials. It opens the local repository read-only and requires a complete snapshot at most two days old for every listed identity. Another machine’s successful backup cannot satisfy that requirement.

## Hermes SSD export

The [capture job](../../../../apps/backup-system/backup-checks/values.yaml) pulls a daily export before the mirror. Cold handoff requires the dedicated [transfer ExternalSecret](../../../../apps/backup-system/backup-checks/manifests/hermes-transfer.externalsecret.yaml). Keep Hermes out of `expected_sources` so planned maintenance can suspend its capture independently. Before a rebuild or key rotation suspend only `controllers.hermes.cronjob` in Git.

1. Generate a dedicated Ed25519 transfer key. Store the unencrypted private key and the console-verified SSH host key in the `id_ed25519` and `known_hosts` fields of the Homelab workload item `backup_hermes_transfer`. The known-hosts line must name `hermes.workstations.svc.cluster.local`. Keep repository credentials off the guest.
2. With the verified private guest inventory, run `ansible-playbook -i "$INVENTORY" ansible/playbooks/hermes-backup.yml -e "hermes_backup_public_key_file=$TRANSFER_PUBLIC_KEY"`. Supply the absolute public key file path. Check that the transfer account can read the published pair but cannot write, open a shell or forward ports. Test a mismatched host key and require failure.
3. Run `sudo systemctl start hermes-export.service` in the guest. The [timer](../../../../ansible/roles/hermes_backup/files/hermes-export.timer) publishes after boot and daily. Only a verified pair appears under `/run/hermes-transfer/data/current/`. Reboot removes it. Wait for a new generation before attempting the first capture after restart.
4. Confirm ESO delivery and the read-only key mount. While the schedule is suspended, check for active capture Jobs before starting a single manual copy. Check its final JSON proof and retain it privately for the restore drill. Verify the source time follows the latest boot and the digest matches the published manifest. Resume `controllers.hermes.cronjob` in Git and confirm its last success time. Leave the roster, maintenance and mirror running.

The [publisher](../../../../ansible/roles/hermes_backup/files/hermes_export.py) filters a private [SQLite-aware backup](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/hermes_cli/backup.py) with [paused routines](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/hermes_cli/backup_keep_host/policy.py). It saves conversation and memory databases, selected memory and skill files, paused schedules, model settings and supported documents. Reinstall bundled skills with the pinned guest release. Project storage, links, browser profiles, login stores and the raw ZIP stay out. Credential detection cannot recognize arbitrary sensitive text or secrets embedded in documents. Keep recovery data private. Oversized, stale or incomplete exports fail. Check the [validator](../../../../apps/backup-system/backup-checks/scripts/hermes_capture.py) for the accepted file types and limits.

The [export service](../../../../ansible/roles/hermes_backup/files/hermes-export.service)
hides `bot-desktop` from the backup process so it skips Chromium’s locked
databases before building the raw ZIP. Leave the desktop running when
testing the service. A standalone `hermes backup` does not use this exclusion.

Only the SFTP init container receives the transfer key. Restrict [host key negotiation](https://rclone.org/sftp/#sftp-host-key-algorithms) to `ssh-ed25519` so rclone requests the same key verified at the console. If verification fails, recheck the guest identity before updating the pin.

The capture container receives the verified input mount read-only, writes `documents@hermes:/work/export` under the existing workstation policy, and restores the exact Kopia root to check its manifest and archive before reporting success. Publication, capture and restore each check SQLite integrity and reject enabled routines even when the archive checksum matches.

After local verification, the [capture job](../../../../apps/backup-system/backup-checks/scripts/hermes_capture.py)
saves and reads back a separate `documents@hermes:/work/proof.json` snapshot
tagged `hermes-proof` with that generation. The proof holds the snapshot ID,
generation, export time, manifest digest and verification time. Both sources
use the existing workstation retention and B2 mirror. A proof failure fails
the job. Publish a fresh export before retrying an already captured generation.

### Confirm the offsite generation

[Stage a receipt-pinned B2 generation](../../operations/velero-recovery.md#select-a-verified-b2-generation)
and [connect read-only to its workstation repository](../../operations/velero-recovery.md#restore-a-workstation-file-from-b2)
using fresh private Kopia configuration and cache paths. Use the expected
local generation for a drill. If the cluster and logs were lost, list
the available exports and choose the intended recovery point by UTC time.

```sh
kopia snapshot list --all --show-identical --json | jq -r '
  .[] | select(.source == {"host":"hermes","userName":"documents","path":"/work/export"})
  | [.tags["tag:utc"], .tags["tag:generation"]] | @tsv'
```

Set `GENERATION` to the exact 32-character ID. From the repository root
use the [project interpreter](../../agent-workflow.md#local-setup). The
[validator](../../../../apps/backup-system/backup-checks/scripts/hermes_capture.py)
uses `datetime.UTC` and `hashlib.file_digest`, which Python 3.9 lacks.

```sh
capture=apps/backup-system/backup-checks/scripts/hermes_capture.py
.venv/bin/python "$capture" read-proof "${GENERATION:?Choose a generation}" > "$PRIVATE/mirror-proof" &&
  .venv/bin/python "$capture" verify-mirror "$PRIVATE/mirror-proof" "$PRIVATE/receipt" "$PRIVATE/recovered"
```

Use an unused output path. For captures predating stored proofs, pass the
saved Job JSON line from the [recovery inventory](../workstations/hermes.md#prepare-the-operator-mac)
as the proof to `verify-mirror`. Never infer
verification time from snapshot time. If either snapshot is missing,
choose another complete pair for recovery. An older pair cannot confirm
a newer capture. After a mirror retry wait for a later freeze if needed.

Inspect the recovered ZIP on an isolated fresh guest with the gateway stopped. Confirm the test document, conversation, memory, custom skill, model settings and disabled schedule. Check for absence of test credentials, browser state and linked project content. Restore Documents to the daily user's Documents directory and the other selected files to a fresh private Hermes home, preserving ownership. Leave projects untouched. Verify fresh sign-ins are required for Hermes, Codex and Chromium before resuming the single gateway and reviewing schedules.

For `config.yaml`, merge only `model` and `auth.adopt_external_logins` from
the sanitized export into the [fresh profile](../workstations/hermes.md#owner-settings-and-plugins).
Preserve `nous.guest: false`, Webapp networking, approvals and fallback
defaults. Leave both provider stores and the old Webapp registration out of
the restore. Reuse the [dashboard client ID](../workstations/hermes.md#one-gateway-for-mac-and-phone)
from Portal. The [guest role](../workstations/hermes.md#owner-settings-and-plugins)
installs the initial plugins. Review their permissions, reinstall any
additional trusted plugins and restore account connections separately.
The export excludes plugin directories and private plugin settings.

For an offline check, hide the active home directory and projects mount.
Use a private network namespace, an empty Codex home and a fresh browser
profile. Compare the restored document digest and open it in LibreOffice.
Check the restored database with SQLite `integrity_check`. A new Hermes
home may try to install dependencies, so provision the pinned runtime
before disconnecting the recovery environment.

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
- [Guest provisioning](../../../../ansible/playbooks/hermes-backup.yml) and [SFTP restrictions](../../../../ansible/roles/hermes_backup/tasks/main.yml)
- [Credential mapping](../../../../apps/backup-system/backup-checks/manifests/backup-workstations.externalsecret.yaml) and [workstation roster](../../../../apps/backup-system/backup-checks/manifests/backup-workstation-sources.externalsecret.yaml)
- [Velero schedules](../../../../apps/backup-system/velero/values.yaml) and [backup alert](../../../../apps/platform-system/grafana/manifests/grafana-alerts.configmap.jsonnet)

## Related pages

- [Backup and recovery](../../architecture/backup-recovery.md)
