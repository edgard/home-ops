# Backup checks

Purpose: maintain the workstation repository and verify that scheduled backups include the expected data.
Status: current. Reviewed against: `bf2f13cc` and this revision.

The dedicated Hermes capture schedule is suspended for retirement.
All other enrolled workstations, maintenance and offsite mirroring retain
their existing schedules.

## Workstation enrollment and maintenance

The workstation jobs use the private backup store and the `backup_workstations` 1Password item. The application opens only the `workstations/` prefix. Its stable `maintenance@homelab` identity owns that repository. The maintenance job applies the global daily and monthly retention policy, expires snapshots across all source identities, and runs full maintenance with Kopia’s default safety settings. It fails if the repository cannot be opened or ownership has changed.

Create the workstation repository **once** on a newly provisioned, intentionally empty primary with `kubectl -n backup-system create job kopia-first-init --from=cronjob/kopia-init`. Inspect the Job’s logs and completion before enrolling any machine. The initialization CronJob stays suspended. Kopia refuses creation if it finds an existing object in the prefix. After primary loss, rehydrate the existing replica and verify its original recovery points before enabling writers or maintenance. Retrying a failed initialization that already created repository objects requires using the maintenance job to finish policy setup. [Kopia’s create-time check](https://github.com/kopia/kopia/blob/v0.23.1/cli/command_repository_create.go#L92-L109)

Set `backup_workstations/expected_sources` to a JSON array containing the exact source identities from the enrolled machines, for example `["documents@mac-host:/Users/example/Documents", "documents@win-host:C:\\Users\\example\\Documents"]`. Keep the roster aligned with the active workstations and their current Documents paths. The coverage job reads this private field separately from the connection credentials. It opens the local repository read-only and requires a complete snapshot at most two days old for every listed identity. Another machine’s successful backup cannot satisfy that requirement.

## Hermes SSD export

Guest root can change the publisher, selected files and manifest together.
Matching hashes and offsite copies cannot establish source trust. If compromise
is suspected, isolate the VM, revoke exposed access from a trusted system
and rebuild from trusted sources. Apply sudo policy only through trusted
[guest provisioning](../workstations/hermes.md#provision-the-guest), never
from an archive. Independently identify a known-good generation and review
it offline before executing restored skills. Keep routines paused until
review and fresh enrollment are complete and exactly one gateway is running.

The [capture job](../../../../apps/backup-system/backup-checks/values.yaml) pulls a daily export before the mirror. Cold handoff requires the dedicated [transfer ExternalSecret](../../../../apps/backup-system/backup-checks/manifests/hermes-transfer.externalsecret.yaml). Keep Hermes out of `expected_sources` so planned maintenance can suspend its capture independently.

Before a rebuild or key rotation, suspend only `controllers.hermes.cronjob`
in Git and drain capture Jobs. Step 2 installs the guest publisher as well
as the key. If the reader is pinned to `"1"`, run step 2 from the matching
V1 role revision. To install the current guest code, first coordinate the
V2 cutover below and verify that the synced reader is pinned to `"2"`.

1. Generate a dedicated Ed25519 transfer key. Store the unencrypted private key and the console-verified SSH host key in the `id_ed25519` and `known_hosts` fields of the Homelab workload item `backup_hermes_transfer`. The known-hosts line must name `hermes.workstations.svc.cluster.local`. Keep repository credentials off the guest.
2. With the verified private guest inventory, run `ansible-playbook -i "$INVENTORY" ansible/playbooks/hermes-backup.yml -e "hermes_backup_public_key_file=$TRANSFER_PUBLIC_KEY"`. Supply the absolute public key file path. Check that the transfer account can read the published pair but cannot write, open a shell or forward ports. Test a mismatched host key and require failure.
3. Run `sudo systemctl start hermes-export.service` in the guest. The [timer](../../../../ansible/roles/hermes_backup/files/hermes-export.timer) publishes after boot and daily. Only a verified pair appears under `/run/hermes-transfer/data/current/`. Reboot removes it. Wait for a new generation before attempting the first capture after restart.
4. Confirm ESO delivery and the read-only key mount. While the schedule is suspended, check for active capture Jobs before starting a single manual copy. Check its final JSON proof and retain it privately for the restore drill. Verify the source time follows the latest boot and the digest matches the published manifest. Resume `controllers.hermes.cronjob` in Git and confirm its last success time. Leave the roster, maintenance and mirror running.

The [publisher](../../../../ansible/roles/hermes_backup/files/hermes_export.py) filters a private [SQLite-aware backup](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/hermes_cli/backup.py) with [paused routines](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/hermes_cli/backup_keep_host/policy.py). It saves conversation and memory databases, selected memory and skill files, paused schedules, model settings and supported documents. Reinstall bundled skills with the pinned guest release. Project storage, links, browser profiles, login stores and the raw ZIP stay out. Credential detection cannot recognize arbitrary sensitive text or secrets embedded in documents. Keep recovery data private. Oversized, stale or incomplete exports fail. Check the [validator](../../../../apps/backup-system/backup-checks/scripts/hermes_capture.py) for the accepted file types and limits.

The V2 publisher inventories selected files before export and rechecks the
source before switching `current`. It compares consistent SQLite copies
rather than hashing changing WAL files. A manifest up to 1 MiB records each
exported path and digest. Budget for the private ZIP, another database copy,
the previous and new exports, and validation scratch. Allow up to 256 MiB
compressed and 512 MiB expanded per selected ZIP. Require a supported
`state.db` (Hermes v1.1.1 schema 35), readable relationships and the required
columns of any optional response or Holographic stores present. The latter
check covers `facts` and `entities`, not plugin behavior. Test the actual
plugin before depending on it. Exported JSON is also YAML: the only settings
are the `openai-codex` provider, the selected `gpt-` model and disabled
external login adoption. Rehearse a schema or provider change before rollout.

The [capture format pin](../../../../apps/backup-system/backup-checks/values.yaml)
keeps the existing publisher working until the Mac operator upgrades it.
`HERMES_CAPTURE_FORMAT: "1"` accepts only the original manifest and exact
sanitized YAML. Both formats check application state, restore the bytes and
read back the proof. Source age measures that restore, **not** completeness:
V1 lacks an independent inventory. An unset pin selects V2. A V2 failure
never falls back to V1.

For the first reader rollout, verify an idle window covering the entire
sync of the scripts ConfigMap and CronJob template. Verify that no Hermes
capture Jobs are running or pending throughout sync. Choose a window with
no scheduled runs and block manual Jobs. If you cannot guarantee this,
suspend capture in a preceding PR, confirm the suspension has synced and
drain all capture Jobs before rolling out the reader. Verify the synced
format pin before resuming capture.

For a new guest or V2 cutover, suspend just this capture in a preceding Git
revision and drain running and pending Jobs. While held, set the pin to
`"2"` in Git and verify the synced template. Apply step 2 from that same
revision. A Git sync does not update the guest. Repeat steps 3–4 with fresh
evidence before resuming the schedule. To roll back, keep capture suspended, restore
the previous pin and corresponding guest files, then publish and test a new
generation. Preserve prior proofs and snapshots.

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
the Job. Only after proof readback does it publish the **source** UTC to
[monitoring](../../architecture/uptime.md#hermes-workstation). Transient
telemetry failures retry the POST, not the snapshot. After a reporting
failure, retry one Job while the same export is still fresh. It requires a
single matching snapshot and proof, restores and verifies the bytes again,
and reports the **original** source time. This does not create another
recovery point. For missing, partial or conflicting evidence, investigate
and publish a fresh generation instead of repairing the previous pair.

### Confirm the offsite generation

Retain the successful capture Job's exact JSON proof independently in
`$PRIVATE/local-proof` and the [approved enrollment](backup-store.md#enroll-the-mirror)
in `$PRIVATE/approved-enrollment`. Keep each version privately off-cluster.
Do not use the mirror's own `read-proof` output or enrollment as independent
evidence. In a private recovery shell, [select the receipt ID](../../operations/velero-recovery.md#select-a-verified-b2-generation)
from B2 versions. Authenticate `b2` for that bucket. Export `B2_BUCKET`,
`RCLONE_CONFIG_REPLICA_ACCOUNT`, `RCLONE_CONFIG_REPLICA_KEY` and the
workstation `KOPIA_PASSWORD` from the saved items without logging values.

Use the [project interpreter](../../agent-workflow.md#local-setup), B2 CLI,
rclone with B2 historical reads, and the pinned Kopia release. Budget disk
and download capacity for **all** `workstations/` objects, a fresh cache
and the selected output. Use a private local filesystem with hard links.
Choose a new output directory name on every attempt. Run from the repository
root. This standalone check stages its own copy; it does not rehydrate storage.

```sh
capture=apps/backup-system/backup-checks/scripts/hermes_capture.py
.venv/bin/python "$capture" verify-mirror "${PRIVATE:?}/local-proof" \
  "${RECEIPT_ID:?Choose an upload ID}" "$PRIVATE/approved-enrollment" "$PRIVATE/recovered"
```

Before contacting B2, the [verifier](../../../../apps/backup-system/backup-checks/scripts/hermes_capture.py)
requires a single `bucket` line matching `B2_BUCKET` on line two of the
[approved enrollment](../../../../apps/backup-system/backup-store/scripts/identity.sh).
It selects that exact upload and compares its bytes and enrollment at the B2
server timestamp. It checks the descriptor, builds a private flat Kopia
view with a new config and cache, then compares the independent and stored
proofs, snapshot identity, tags, inventory and restored bytes. Require
export ≤ verification < freeze ≤ mirror check ≤ upload ≤ now. A retry of
an old freeze cannot confirm a later capture. Never use partial output or
infer proof time from snapshot time.

For a pre-V2 generation with independent proof, substitute `verify-legacy-mirror`
in the same command. This still requires the exact receipt, enrollment,
timestamps, snapshot, application data and proof, but cannot prove the
original selection was complete. Never retry a failed V2 check in legacy mode.
When independent evidence is lost, use the
[isolated read-only recovery copy](../../operations/velero-recovery.md#restore-a-workstation-file-from-b2)
and the matching historical reader for **salvage only**. List both sources
with `kopia snapshot list --all --show-identical --json`, compare generation,
UTC, saved checksums and any available proof, and inspect the recovered data
offline. Do not treat legacy salvage or a missing pair as confirmed coverage.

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
