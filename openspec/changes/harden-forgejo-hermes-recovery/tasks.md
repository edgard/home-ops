# Tasks
Use red-green-refactor for each change. Reproduce failure offline with synthetic inputs first, then verify positive and rejection paths. Keep only small serial tests eligible under validation/README.md. Use external scratch for other checks.
## 1. Hermes evidence and access
- [x] 1.1 Verify the selected V2 inventory, required schema and sanitized settings. Recomputed-checksum failures, the actual upstream backup on a disposable profile, Debian Python and the slim Job interpreter were checked.
- [x] 1.2 Bind the restore to independent proof, versioned receipt and enrollment. Real Kopia and rclone with synthetic storage rejected wrong snapshots, time errors, duplicate fields and missing packs despite a warm original cache.
- [x] 1.3 Guard renewal and reread the target. Tested same-name foreign configs, links, an edit during enrollment and real synthetic certificate renewal with a stub Kubernetes client.
- [x] 1.4 Update Hermes, Backup checks, Backup store, Backup and recovery and Velero recovery. Check separate V1 and V2 restore paths without automatic downgrade.
## 2. Monitoring
- [x] 2.1 Emit verified source UTC after proof readback. Replayed pre-boot success, eligible daily starts, missing and future inputs and recovery across the 30h boundary with vmalert-tool.
- [x] 2.2 Wire Blackbox through VictoriaMetrics to Grafana. Tested synthetic HTTPS statuses, redirects, TLS failures, absent targets, fresh holds and expiry separately from the live route.
- [x] 2.3 Update Uptime monitoring, Blackbox Exporter, VictoriaMetrics and Grafana wiki pages. Match rendered labels and hold semantics.
## 3. Forgejo
- [x] 3.1 Share check.php across production and drill startup. Pinned Forgejo 17.0.5 and PHP fixtures tested WAL-only schema, unsupported migrations, missing tables and corrupt or unrelated data without changing source bytes.
- [x] 3.2 Test enrollment with API dry-run defaults and synthetic Pod substitutions. Each of six changed staged keys failed before persistent initialization in the rootless image. Clean enrollment and verification passed.
- [x] 3.3 Render held selfhosted applications and reject unreleased writers, pollers and revision drift. Exercise restored first release, fresh installation and existing-root retry separately offline.
- [x] 3.4 Check positive controls and fence failures with synthetic inputs. Update Forgejo, Forgejo Runner, GitOps delivery, Secrets maintenance and Velero recovery with revocation, hook and queue checks.
## 4. Disk lifecycle
- [x] 4.1 Test parent mount conflicts and narrowed templates, foreign mounts, expected empty SSD bind and concealed storage. Preview writer holds using server dry-run without applying them.
- [x] 4.2 Separate disk staging and publication. Fault injection covered lock loss, late writers, changed mounts before and during binding and root corruption. Document recovery without adopting partials.
- [ ] 4.3 Deliver the stricter launcher policies and KubeVirt notes separately with Hermes halted. The proposed policies were compared with Kubernetes 1.37.4 and KubeVirt 1.10.0. Offline shape tests and API dry-runs do not establish enforcement.
- [x] 4.4 Verify masks on disposable unit trees and require an independent rescue guard. Update Storage, Hermes and Launcher checks for reversible holds, console access and rollback.
## 5. Integration and release
- [x] 5.1 Check wiki log and monthly review, list affected pages for PR Wiki review, run wiki tests, task fmt, task check and strict OpenSpec validation. Inspect diff and ignored artifacts.
- [x] 5.2 Prepare the operator checklist below. These are acceptance gates, not results from the implementation tests.

## Operator acceptance — not performed by CI

Use the [recovery runbook](../../../docs/wiki/operations/velero-recovery.md). Before any cutover, rehearse rollback on matched disposable targets. Stop on missing evidence. Retain private records off-cluster; report only revision, timing, outcome and unresolved checks, never credentials, backup contents or access inventories.

- [ ] Restore copies for both live-site and cold Forgejo recovery. Match the Velero upload and B2 generation. Prove the frozen handoff has no writers or pollers. Require the network control to work before the fence, fail after it and preserve loopback. Verify the database, secret fixture, repositories and denied obsolete access before reopening routes.
- [ ] Reconcile queued work, hooks, mail and runner registrations. Check owner and non-owner tailnet SSH, cross-network Git round trip and controlled mail delivery. Release the sole runner last. Roll back using matching data, release and keys under the same fence.
- [ ] On separate disposable storage, exercise each disk loss, withdrawal and reversal of writer holds, positive and negative launcher admission, interruption and retirement. Preserve the surviving binding. Prove console login and offline rollback with no network or automated work on the retained OS, including after reverting VM intent.
- [ ] Rehearse renewal, denial and withdrawal using a disposable identity and the Mac operator workflow. Check the real credential separately when renewal is due; do not interrupt working access for this test.
- [ ] Coordinate the [V2 cutover](../../../docs/wiki/apps/backup-system/backup-checks.md#hermes-ssd-export). Check route failure, hold and resume, unattended restart and direct TLS 401. Require source time after boot, single proof and a fresh receipt-pinned B2 restore with empty cache. Compare selected data, disabled schedules and required fresh sign-ins; prove rollback to a matched pair.
