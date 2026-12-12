# Tasks

## 1. Capture the baseline

- [x] 1.1 Record the starting revision and tool versions. In private disposable exports, count operational assertions by module and map them to callers, protected inputs and failure behavior. Exclude pytest assertions.
- [x] 1.2 Reproduce the missing ApplicationSet values failure under normal Python, -O, -OO and PYTHONOPTIMIZE=1 and 2. Record direct and command exit results with an independent harness.
- [x] 1.3 Record non-test validation lines, chart pulls and renders, parsed resource identities and payloads, alert inventory and both offline recovery batches. Keep sensitive fixtures and outputs outside the checkout.

## 2. Make validation independent of optimization

- [x] 2.1 Replace assertion-dependent checks in sources.py, helm.py and kubernetes.py. Exercise duplicate apps, invalid Git and chart inputs, invalid Kubernetes target, missing or invalid release CRDs and empty renders.
- [x] 2.2 Convert data.py guards and check each failure family independently, including populated Secrets, PVC rollout, shared media permissions, Paperless data protection and Velero coverage. Verify sentinel values stay out of diagnostics.
- [x] 2.3 Harden alert_inventory.py for invalid and duplicate names, duplicate scrape identities, missing or mismatched markers and duplicate sections. Verify both check and write modes preserve original bytes on failure. Test stale valid inventory, explicit correction and an idempotent second run.
- [x] 2.4 Compare valid and invalid outcomes across optimization settings using fresh interpreters. Test direct calls and module commands. Exercise task generate, task generate:check, task lint:kubernetes and task check in clean and mutated disposable exports with default and optimized environments. Confirm the expected check causes each failure.
- [x] 2.5 Verify production validation has no remaining assertion-dependent decisions. Retain only a small deterministic offline regression for a demonstrated data or credential risk within validation/README.md policy. Record the cost of the fix separately.

## 3. Simplify ApplicationSet validation

- [x] 3.1 Compare the hardened selector with a smaller implementation separating branch handling and source checks. Exercise ordinary and separate CRD sources, equivalent whitespace, quoting and includes in different orders.
- [x] 3.2 Reject coordinated repository and revision drift, category, destination and release drift, literal lookalikes, alias and values substitution, extra overrides, directory scope changes, unsupported branches and changed CRD source or skip behavior.
- [x] 3.3 Compare failure attribution, valid outputs, pulls and renders. Land the simpler candidate only with demonstrated parity. Otherwise record the reasons to retain the hardened version.

## 4. Review storage admission

- [x] 4.1 Map storage_bindings and its Ansible caller to the platform-recovery requirements. Compare the current helpers with isolating inventory classification and mode decisions. Preserve the plugin interface and independent recovery checks.
- [x] 4.2 Replay synthetic existing, existing with recovery evidence, prepare and empty inventories. Compare sorted missing diagnostics, optional backup-store, required media, extra claims, unavailable APIs, compatible pending retries and bound results.
- [x] 4.3 Exercise retained and foreign storage, mismatched claim and cluster UIDs, PV affinity, CSI handles, dataset GUIDs, evidence gaps and active writers. Verify no newly permitted release or creation and no raw inventory disclosure.
- [x] 4.4 Run task test -- validation/test_platform_recovery.py, playbook syntax checks and the actual filter through an offline Ansible task. Compare outputs and errors. Keep the current structure if extraction adds indirection without a demonstrated benefit.

## 5. Investigate outstanding operational items

- [x] 5.1 Confirm cluster and read-only access. Repeat the authenticated Argo and metadata comparison after natural reconciliation per docs/wiki/architecture/gitops-delivery.md. Record coverage, replacements and differences from PR #622. Keep inaccessible checks open.
- [x] 5.2 Check the initial Argo admin and Talos bootstrap objects against provisioning policy using metadata only. Record ownership, continuing need or uncertainty and the next check without reading Secret contents or rotating credentials.
- [x] 5.3 Check the verification Restore against drill and retention evidence. Classify failed pods by owner, timestamps, replacement readiness and latest backup job results. Distinguish active failures from historical records and leave all resources intact.
- [x] 5.4 Reproduce or rule out the cryptography warning using locked dependencies and offline syntax checks. Identify the emitting package and affected command. Document a supported follow-up without suppressing warnings or updating dependencies.
- [x] 5.5 Summarize sanitized evidence, confidence, owner and next step per finding. Specify prerequisites, verification and recovery options for any separately proposed remediation.

## 6. Review cost and integrate

- [x] 6.1 Document the permanent validation review criteria in validation/README.md. Compare each candidate against native coverage, line counts, chart pulls and renders using the same baseline. Separate mandatory growth from optional reductions and preserve offline boundaries.
- [x] 6.2 Check docs/wiki/agent-workflow.md, docs/wiki/architecture/validation.md, docs/wiki/architecture/gitops-delivery.md, docs/wiki/architecture/storage.md and docs/wiki/operations/velero-recovery.md. Update changed explanations and docs/wiki/log.md per wiki rules.
- [x] 6.3 Compare final deployment inputs, parsed renders, alert rules and offline recovery outputs with the baseline. Explain every difference and rehearse reverting optional refactors while retaining optimization safety.
- [x] 6.4 Run task fmt, task check with the verified MetricsQL runner, focused wiki tests and openspec validate --all --strict. Review tracked and ignored files and remove task-owned scratch material.
- [ ] 6.5 Prepare one draft PR with separately reviewable commits, the cost comparison, temporary test results, operational findings and wiki review. Verify file scope and Format, Lint, Tests and Quality Gate at the final head.
