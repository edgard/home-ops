# Tasks

## 1. Verify and repair the local tool environment

- [x] 1.1 Record the starting revision, working tree, Python version, lockfile, collection locations and offline recovery prerequisites. Recount duplicate Ansible plugins and compare contents without exposing operator settings. Verify the affected environment belongs to this checkout and is idle.
- [x] 1.2 If affected, preflight locked dependencies and verified Jsonnet availability, preserve the original environment privately outside the checkout and rebuild at the original path. Verify interpreter and executable paths, unchanged locks and untouched collections. If already clean, document the verified no-op.
- [x] 1.3 Run Ansible syntax checks, `task generate:check` and both offline recovery renders into fresh private destinations. Confirm duplicate plugin warnings are gone, batch identities and keys match and no cluster or credential operations occurred. Restore the original environment on failure. Remove disposable copies only after verification and preserve any unrelated local files.
- [x] 1.4 Rehearse restoration in a disposable environment. Compare the working procedure with docs/wiki/agent-workflow.md and correct any durable setup gaps. Keep machine-specific evidence out of tracked files.

## 2. Close both deployment validation gaps

- [x] 2.1 Capture the clean application inventory and rendered resource identities and payloads privately. In separate disposable exports reproduce the nonexistent values file and Bazarr boot mount mutations independently. Record each baseline outcome.
- [x] 2.2 Check effective ApplicationSet inputs against the existing local render. Exercise missing and cross-app values files, alias drift, overrides, coordinated Git revision and repository changes, destination and release drift, chart identity and both CRD branches. Verify equivalent quoting, whitespace and include order pass.
- [x] 2.3 Resolve boot, media and script mounts on each of the six verifier init containers. Reject wrong source, path, claim, writable access, ambiguous mounts, subPath and subPathExpr. Verify a correct main-container mount cannot mask a broken verifier. Preserve the two reload patterns and each application's media access.
- [x] 2.4 Repeat each original failure independently through `task lint:kubernetes` and `task check`. Confirm failures identify the affected field or app safely, the restored tree passes and offline asset checks still need no chart downloads.
- [x] 2.5 Update validation/README.md and the validation and GitOps delivery wiki pages for the exact coverage. Check the documented commands and verify no extra chart render or cluster login was introduced.

## 3. Make missing claim failures actionable

- [x] 3.1 Reproduce the existing-installation metadata lookup failure with synthetic inventory. Identify where missing identities can be lost in earlier coverage checks and verify the actual Ansible caller receives a sanitized diagnostic.
- [x] 3.2 Report missing required namespace/name pairs deterministically before binding inspection. Exercise existing, restored and empty-site handoff with multiple missing claims, extra claims, missing media, optional backup-store, invalid bindings and unavailable APIs. Confirm release remains blocked on unsafe inputs.
- [x] 3.3 Verify fresh preparation still returns only eligible absent appdata claims and rejects foreign or retained storage. Run `task test -- validation/test_platform_recovery.py` and retain a small offline regression for the concrete data risk if needed.
- [x] 3.4 Document the operator response in the storage or Velero recovery wiki page. Verify guidance preserves the selected mode and requires inspection before any creation or retry.

## 4. Verify Argo orphan ownership

- [x] 4.1 Confirm the intended cluster and authenticated read-only Argo access. Capture revision, time, project, namespace, reporting applications and coverage. If access is incomplete, report the gap and leave direct verification open.
- [x] 4.2 Compare authenticated orphan nodes with same-window Kubernetes metadata, tracking, owner UIDs and desired resources. Deduplicate by group, kind, namespace, name and UID. Repeat after normal reconciliation and distinguish replacements, inaccessible resources and count differences.
- [x] 4.3 Compare with PR #621's aggregate evidence and investigate initial admin material, bootstrap token lifecycle and the verification Restore using metadata only. Reconcile current totals across expected outputs, Git gaps, stale candidates and unknowns. Give each unresolved group an owner and next check.
- [x] 4.4 Deliver sanitized findings and any durable procedural corrections to docs/wiki/architecture/gitops-delivery.md. Verify that no Secret contents, credentials or raw runtime logs enter the PR and no live writes, refreshes or suppressions occurred.

## 5. Reduce redundant validation

- [x] 5.1 Map checks in sources.py, configmaps.py, inputs.py and kubernetes.py to the failures they detect and their native or independent counterparts. Record non-test Python size, chart pulls and render count using the same measurement before and after.
- [x] 5.2 Evaluate concrete simplifications in disposable fixtures. Compare valid output and rejection of selection drift, missing inputs, unsupported Secret templates, unsafe imports, incomplete recovery batches and broken media verification. Keep independent recovery and credential checks.
- [x] 5.3 Land only reductions with demonstrated parity, or document why each candidate should remain. Record net changes separately from the new coverage. Verify validation/README.md still describes the actual responsibilities.

## 6. Integration and review

- [x] 6.1 Compare the final render, deployment files, alert inventory and private recovery outputs with the baseline. Explain all differences. Verify rollback of tracked changes independently of the local rebuild.
- [x] 6.2 Follow the wiki log and review rules and run `task test -- validation/test_wiki.py`, `task fmt`, `task check` and `openspec validate --all --strict`. Verify required MetricsQL coverage, review ignored files and remove task-owned temporary fixtures.
- [x] 6.3 Prepare one draft PR with separately reviewable commits and sanitized evidence for all five workstreams. Verify file scope, Format, Lint, Tests and Quality Gate against the final head. Report operational gaps separately from CI results.
