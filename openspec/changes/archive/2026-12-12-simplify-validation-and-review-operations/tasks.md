# Tasks

## 1. Consolidate discovery

- [x] 1.1 Record the starting revision and independent application, asset, alert, wiki, claim and credential inventories outside the checkout. Reconcile differences from 46 children plus root and 22 standalone maps across 16 apps before changing discovery.
- [x] 1.2 Consolidate typed source enumeration in validation/sources.py and migrate validation consumers. Confirm deterministic ordering, no duplicated documents and unchanged independent wiki and Ansible inventories.
- [x] 1.3 Replace the template substring check with structural selection checks. Exercise reordered and reformatted alternatives with and without crdSource. Reject wrong generator, path, recursion, suffix, exclusion, duplicate source and unsupported expressions.
- [x] 1.4 In temporary exports reject nested files, symlinks, stray Jsonnet, malformed apps and category scripts containing deployment inputs. Confirm alert inventory, schema, Pluto and Velero coverage still see their intended inputs.
- [x] 1.5 Document selection boundaries in docs/wiki/architecture/gitops-delivery.md and run `task test -- validation/test_wiki.py` against the independent application list.

## 2. Simplify confined rendering

- [x] 2.1 Compare native import restriction with the literal grammar in temporary fixtures. Record rejected inputs, dependencies and duplicate logic, and select the smallest approach that prevents unauthorized reads before evaluation.
- [x] 2.2 Simplify validation/configmaps.py and consolidate the renderer pin used by Task and validation. Check the deployed Argo version's dependency, platform checksums and CI verification. Reject missing, mismatched and timed-out binaries with sanitized errors.
- [x] 2.3 Compare all standalone objects with native renders twice from trusted committed inputs and an offline export. Check Unicode, final whitespace, metadata and embedded templates. Reject dynamic or binary imports, untracked Git inputs, path escapes, NULs, wrong namespaces and duplicate identities without displaying payloads.
- [x] 2.4 Implement atomic no-overwrite publication of the private staged directory. Verify exact Velero and backup-store names and keys offline. Simulate a bad second document, interrupted staging, failure of the final operation and interruption on either side of it. Verify only absent or complete private output and preserve existing or concurrently created destinations, including empty directories.
- [x] 2.5 Update validation/README.md and docs/wiki/operations/velero-recovery.md for the chosen approach. Update docs/wiki/agent-workflow.md and verify its upgrade steps point to the single Jsonnet pin, platform checksums and Argo compatibility check. Replay the documented render steps offline without applying objects and confirm `task generate:check` leaves tracked files untouched.

## 3. Check required workload inputs

- [x] 3.1 Catalogue reference forms and dynamic producers across the baseline render. Document supported fields and any exact external owner contracts in validation/README.md. Explicitly exclude service-account injection, credential validity and operator-specific custom resource fields. Confirm every required reference in scope has a disposition.
- [x] 3.2 Extend the existing serial Kubernetes pass with namespaced producer and key lookup. Verify chart and directory producers in both orders, binaryData, Secret key names, duplicate targets and implicit and explicit ExternalSecret targets. Compare synthetic untemplated and default or explicit Replace outputs with Ansible. Confirm both reject Merge templates, templateFrom, dataFrom and ambiguous mappings.
- [x] 3.3 Check standard Pod templates including init containers and jobs. In temporary fixtures exercise env, envFrom, projected sources, direct volumes, renamed items, static subPath, optional absence, wrong namespace or kind and stale exceptions. Check direct imagePullSecrets by namespace and name. Exercise controller-produced inputs and dynamic file selections with exact, missing, mismatched and overly broad contracts. Verify failures identify fields without values.
- [x] 3.4 Verify all six media consumers against the independent application-assets expectations. Accept automatic reload for qBittorrent and Unpackerr and explicit targets for the other four. Reject missing pairs, swapped maps, wrong wave, script, mount, invocation and broken reload wiring.
- [x] 3.5 Repeat the isolated Bazarr deletion. Confirm `task lint:kubernetes` and `task check` fail on that dependency and a restored checkout passes. Confirm required CI Lint propagates failure to Quality Gate without another chart render.
- [x] 3.6 Update docs/wiki/architecture/validation.md and the validation command table. Verify the asset-only command runs offline and document why a successful run alone cannot establish reference coverage.

## 4. Audit Argo resource ownership

- [x] 4.1 Add a read-only procedure to docs/wiki/architecture/gitops-delivery.md. Exercise shared namespace, UID replacement, clean inventory and restricted access examples without reading Secret bodies or mutating state.
- [x] 4.2 Run the procedure against the intended cluster and repeat after normal reconciliation. Record time, revision, project and namespace coverage, warning-bearing Applications and deduplicated objects separately in sanitized review evidence. Record any coverage gaps explicitly.
- [x] 4.3 Compare each finding with desired state, tracking and owner chains. Reconcile totals across expected, missing ownership, potentially stale and unknown groups. Give each unresolved item a next check and responsible owner or escalation path.
- [x] 4.4 Record disposition and remaining warnings. For proposed exceptions demonstrate scope and unrelated orphan visibility offline. Route remediation through separate review and confirm the audit changed no resources or monitoring policy.

## 5. Review Ansible responsibilities

- [x] 5.1 Map Task and playbook callers to storage.py, claims.py, handoff.yml, reconciliation.py, secret_delivery.py and scoped.py. Deliver a decision table identifying pure checks, mutations, independent checks and duplicated policy.
- [x] 5.2 Simulate fresh, restored and existing installations offline. Verify foreign data, missing claim coverage, bad CSI evidence, writable mounts, lock replacement, divergent revisions and changing child ownership fail at the intended stage. Check independent 300 and 600 second maximum deadlines and late success rejection.
- [x] 5.3 Exercise synthetic Git-only and full credential scopes, implicit targets, unsupported Merge rejection, template drift, stale readiness, empty keys, failed rotation and concurrent edits. Confirm rollback verification, redaction and no provider or cluster writes.
- [x] 5.4 Record a keep, simplify or separate follow-up decision per boundary with failure evidence and regression risk in the review. Cross-check storage, secrets and backup-recovery wiki pages and correct factual gaps only. Preserve existing behavior.

## 6. Evaluate tool provisioning

- [x] 6.1 Inventory Task, CI and workstation versions, installation steps, integrity checks, locks, update automation and recovery prerequisites. Deliver a matrix covering Format, Lint, Tests and operator tasks.
- [x] 6.2 Compare the baseline with an isolated candidate such as mise on macOS and Linux. Record architecture, fresh and cached setup, duplicate pins, checksum failures and offline recovery behavior. Mark unavailable measurements explicitly.
- [x] 6.3 Verify public Task invocations, locked Python and provider behavior, CI job isolation and mandatory MetricsQL coverage against the matrix. Record gaps and fallback steps without changing contributor installations.
- [x] 6.4 Deliver the comparison and a keep, defer or migrate recommendation in review evidence. Require verified parity and measurable savings for a migration proposal. Check validation/README.md against the retained workflow and leave adoption to a separate change.

## 7. Integration and delivery

- [x] 7.1 Compare final deployment inputs, rendered identities and payloads, alert inventory and recovery outputs with the baseline. Explain any differences before proceeding. Rehearse reverse-order rollback in a disposable checkout and verify restored checks.
- [x] 7.2 Follow wiki review and log conventions and run `task fmt`, `task check` and `openspec validate --all --strict` before committing. Inspect tracked, untracked and ignored files and remove task-owned scratch material. Keep only eligible small serial offline regression tests under the validation guide.
- [x] 7.3 Prepare one draft PR with separately reviewable commits and sanitized results for all six groups. Verify the final file list, required CI jobs, all configured MetricsQL scenarios and Quality Gate. Keep unresolved live findings distinct from implementation failures.
