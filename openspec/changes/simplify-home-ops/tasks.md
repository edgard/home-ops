# Tasks

Use one reviewable commit per numbered group. For every group, update affected wiki explanations alongside the change and record pages checked. Before each commit run `task fmt`, `task check`, `git diff --check` and inspect the staged diff and `git status --short --ignored`. From group 6 also run `task generate:check`. Keep only small serial offline regressions allowed by validation/README.md. Put temporary comparisons, logs and fixtures outside the checkout.

## 1. Recovery writer fence

- [x] 1.1 Refresh master and check overlapping PRs. Record the base SHA, branch codex-home-ops-simplification, working tree including ignored files, public task list, task check results and monthly wiki review status before implementation.
- [x] 1.2 Capture baseline resources, chart inputs and tool versions in a private temporary directory outside the checkout. Verify counts for apps, claims and ExternalSecrets and record any difference from 660fe09b. Before implementation capture the read-only baseline in 13.2, including existing alerts and failures, or record access limitations.
- [x] 1.3 Reproduce writable ancestor exposure in test_platform_recovery.py. Normalize mount paths and literal subpaths and reject unresolved writable overlap. Assert root, parent and child rejection, sibling and read-only acceptance.
- [x] 1.4 Exercise Pods, regular/init/ephemeral mounts, controllers, completed Jobs, missing APIs and PVC templates. Check backup-store, node-exporter and storage-maintenance mounts against the policy and verify storage and Velero recovery wiki instructions.

## 2. Credential delivery

- [x] 2.1 Reject empty required provider fields. Mock scoped reads and prove Git-only access, single-vault enforcement and no secret-bearing failure output. Check secrets architecture and maintenance pages.
- [x] 2.2 Normalize supported ESO defaults and compare store, target, template and mappings before and after patch. Test a stale Velero cloud template, reordered mappings, ambiguous forms and correct live defaults. Exercise both workstation manifests with omitted targets through actual lookup construction and verify populated sources.json and the three direct workstation keys. Test templated cloud output separately.
- [x] 2.3 Require populated decoded output keys under no_log. Test stale UID, generation, timestamp, annotation, synced version, missing keys and deadline expiry with synthetic resources.
- [x] 2.4 Exercise replacement, client renewal, ambiguous writes with the previous token still present, concurrent edits and failed rollback against mocked calls. Confirm conditional updates and distinct redacted outcomes without contacting 1Password.

## 3. Storage inventory and coverage

- [x] 3.1 Extract pure claim classification in the platform role. Verify raw and rendered default-class claims, static exceptions, duplicate names, unsupported selectors, prebinding, sources and modes in fixtures.
- [x] 3.2 Compare bounded recovery selection with independent full-render enumeration and both Velero schedules. Demonstrate rejection of omitted claims, implicit claim templates and unenrolled namespaces.
- [x] 3.3 Exercise chart unavailability before claim mutation and verify recovery uses only candidate charts from committed inputs. Check storage, backup-recovery, Velero app and recovery pages against the resulting inventory.

## 4. Platform orchestration

- [x] 4.1 Consolidate forwarding-only includes and scope identical Kubernetes defaults. Compare playbook task order and mocked client arguments for bootstrap, preparation, handoff and destroy.
- [x] 4.2 Extract readiness predicates and keep final rereads. Simulate root revision drift, changed owner UID, missing children, concurrent lock replacement and a writer arriving before release. Assert no incorrect handoff success or foreign lock deletion.
- [x] 4.3 Bound requests and delays by remaining budgets. Exercise late success and timeout paths with simulated time, verify redacted stage reporting and separate 300-second and 600-second budgets. Compare first release with existing-root behavior and check GitOps delivery and secrets maintenance pages.

## 5. Storage and Talos internals

- [x] 5.1 Split evidence, storage class, static binding, CSI and dataset checks. Exercise verified empty and partially prepared sites, foreign data, missing claims and restored handles with matching or stale evidence.
- [x] 5.2 Simulate wrong hardware, pool, dataset, snapshot, missing hold and subsequent writes. Confirm release stays blocked and observers and consumers are cleaned up.
- [x] 5.3 Reuse only equivalent Talos predicates. Compare generated, staged, maintenance and routine apply decisions including four-member release, installer alignment, uplink, CPU policy and reset safeguards. Verify stale configuration, wrong boot disk serial and missing teardown confirmation block mutation. Check Talos bootstrap and storage guidance.

## 6. Application asset generation

- [x] 6.1 Add app-local declarations and a narrow validation/assets.py adapter using isolated client dry-run. Verify deterministic metadata and exact file bytes with temporary fixtures and no valid kubeconfig.
- [x] 6.2 Implement task generate and task generate:check, provision the pinned CI client and integrate formatting and drift checks now. Verify repeat generation, stale detection, missing sources, duplicate keys, path boundaries and unowned output refusal.
- [x] 6.3 Document prerequisites and ownership in agent workflow and validation guidance. Verify task check leaves tracked files unchanged and synthetic Renovate edits survive regeneration. Exercise task generate, task fmt, task generate:check and task fmt:check twice with formatter-compatible alert YAML and byte-sensitive script fixtures. Include application Python in Ruff, check shell syntax and ShellCheck, and parse native JSON. For groups 7–9 first prove exact extraction against baseline payload bytes before running formatters. Then review formatting changes separately, verify program behavior and compare final generated data byte-for-byte with the maintained sources. Confirm no second-pass diff.

## 7. Backup programs

- [ ] 7.1 Extract coverage.py and kopia.sh beside backup-checks and generate its existing ConfigMap. Compare original payload bytes before formatting, mounted modes and paths, and load tests directly from the maintained Python module.
- [ ] 7.2 Extract backup-store scripts and bucket policy using original deployed keys. Verify ShellCheck, shell syntax, JSON parsing, Ruff and final source-to-payload equality including enrollment descriptor ordering.
- [ ] 7.3 Use a synthetic roster excluding Windows Documents and prove other required sources still fail when stale, without hardcoding exclusions or touching private enrollment. Simulate missed slots, incomplete uploads, workstation exclusions, wrong maintenance owner, identity mismatch, capped deletions, interrupted replication and invalid receipts with isolated fake commands. Confirm no unverified snapshot release and check backup-store, backup-checks and recovery pages.
- [ ] 7.4 Compare daily/monthly schedules, TTLs, retention, S3 prefix isolation, read-only snapshot mounts, dropped capabilities, receipt publication and matching GUID cleanup. Test rejection above 1000 deletes and successful release using fakes only.

## 8. Grafana assets

- [ ] 8.1 Extract individual dashboard JSON and alerting YAML into Grafana. Verify provisioned UIDs, panel IDs, queries, layout, links, variables, datasources, rules, notification templates and final newlines against baseline.
- [ ] 8.2 Update inventory derivation before ConfigMap generation and keep the previous entry point working. Run both paths twice and verify identical committed outputs and unchanged alert timing.
- [ ] 8.3 Extract relay.py, verify baseline bytes before formatting and test the formatted program with a fake Linear API. Verify allowlisted fields, stable episode IDs, retries, recovery, administrative handling, localhost binding, request limits, timeouts, redaction and recovery preserving notes. Check Grafana, uptime and Argo CD pages.

## 9. Media startup

- [ ] 9.1 Reserve only apps/media/_shared in discovery. Verify malformed app directories still fail and Argo, wiki and alert inventories retain exactly the expected applications.
- [ ] 9.2 Extract verify-media.sh and generate six independent ConfigMaps. Compare boot ID and mount checks and simulate wrong boot and wrong dataset. Verify read-only init mounts, sync waves and targeted or existing automatic Reloader coverage.
- [ ] 9.3 Render Bazarr, Jellyfin, qBittorrent, Radarr, Sonarr and Unpackerr independently. Verify independent image bumps, ConfigMaps, reload annotations and unique settings. Reject cross-app startup dependencies. Remove redundant LinuxServer defaults only with identical renders and check the six app pages and shared media decision.

## 10. Validation and monitoring

- [ ] 10.1 Separate Helm invocation within flat validation modules. Compare every rendered resource, retry and redaction behavior, private Helm homes, Kubernetes capability flags, external CRDs, schema conversion, Pluto and Paperless checks.
- [ ] 10.2 Derive the testing release from the deployed VictoriaMetrics tag, verify the official artifact checksum and expose VMALERT_TOOL in CI. Confirm missing, mismatched and unavailable binaries fail CI while local offline tests remain usable.
- [ ] 10.3 Run the six existing MetricsQL cases with matching tooling. Add distinct unexpected controller outage, Suspended application and old last-success cases with fresh unsuspended input. Verify pending and recovery windows and fail CI on zero selection, omissions or skips. Record evidence in the PR and leave the separate durable-alert-coverage change intact. Check validation and uptime guidance.

## 11. Task and CI simplification

- [ ] 11.1 Factor repeated scoped invocation and environment checks. Diff task names, aliases, arguments and safeguards against baseline using dry runs or mocked commands, including platform:create and argo:sync filtering.
- [ ] 11.2 Reuse only equivalent installer steps. Verify action pins, Renovate extraction, profiles, checksums, timeouts, JUnit publication, Quality Gate dependencies and one full serial render. Check agent workflow and validation README commands.

## 12. Terraform equivalence

- [ ] 12.1 Use locals for repeated Tailscale addresses. Compare decoded ACL, DNS and approved prefixes offline. Verify unchanged resource addresses, B2 backend, provider constraints and variable diagnostics.
- [ ] 12.2 Run task lint:terraform with locked providers and backend disabled. Confirm unchanged lockfile, workspace, credential scope and private plan handling and check Terraform guidance without applying changes.

## 13. Integrated review and draft PR

- [ ] 13.1 Compare fresh master and candidate with identical inputs by group, kind, namespace and name. Review images, commands, environment, probes, security, RBAC, routes, storage, schedules, policy, alerts and bootstrap ordering. Document each nondeterministic exclusion and intentional media change. Check the existing ApplicationSet against both trees and confirm colocated source YAML stays outside Argo manifest selection. Block unexplained differences.
- [ ] 13.2 Repeat the baseline read-only live checks of node and context, Argo ownership and health, PVC/PV/OpenEBS inventories, storage classes, mounts, ESO status, Velero runs and uploads, coverage, mirror and maintenance history, targets and alerts. Record pre-existing failures and inaccessible checks separately. Never fetch Secret payloads or trigger operations.
- [ ] 13.3 Compare maintained and generated line counts, duplication, task counts, validation runtime, tool prerequisites, resource totals and test skips. Remove obsolete adapters and temporary fixtures. Verify wiki links, source catalog and monthly review obligations.
- [ ] 13.4 Run final generation convergence and all gates. Inspect staged, ignored and full PR file lists, remove task-created scratch artifacts and verify a clean tree. Open one draft PR titled refactor: simplify application maintenance, recovery and validation with a commit guide, results, limitations, wiki review and rollback instructions. Include a pre-merge freshness and CI recheck, prior-tree render comparison, six possible Recreate interruptions, post-merge observations and revert ordering in the PR. Verify original inline scripts can return without a missing ConfigMap or storage change. Stop before merge.
