# Tasks

## 1. Compatibility release

- [x] 1.1 Refresh master, inventory all selectors, payloads, consumers and read-only live health. Record baseline counts, current repo-server version, matching go-jsonnet and adoption criteria in the PR.
- [x] 1.2 Expand only the app manifest selector. Verify existing YAML still selects exactly once and test mixed selection, native file exclusion and rollback with temporary fixtures. Document the compatibility window in GitOps delivery and the wiki log.
- [x] 1.3 Run task fmt, task check, wiki checks, diff and artifact review. Deliver through a protected PR. Verify root and every owned child at the compatibility SHA with the expanded selector and no missing resources before conversion.

## 2. Conversion and tooling

- [x] 2.1 Pin and verify compatible Jsonnet tooling for CI, local and offline recovery. Check valid and missing tools, timeouts, import scope and sanitized rejection of unsafe input. Update agent workflow and validation prerequisites.
- [x] 2.2 Render selected ConfigMaps into private validation output and integrate with raw checks and Velero coverage. Exercise duplicate, malformed, non-ConfigMap and unselected inputs. Verify serial Helm validation and unchanged claim and ExternalSecret inventories.
- [x] 2.3 Convert all 22 maps using the design inventory. Compare parsed identities, metadata and byte strings after formatting. Preserve native script and configuration checks. Review all affected app pages, source catalog and wiki links.
- [x] 2.4 Move shared verification to category scripts. Check discovery failures, shared-only changes across six consumers, waves, reloads, boot and mount safeguards and unchanged unrelated apps. Update the shared media decision.
- [x] 2.5 Remove the custom generator, declarations and obsolete formatter and CI exceptions. Preserve public tasks and both inventory entry points. Simulate stale inventory and a dependency edit. Verify convergence and read-only checks, all nine MetricsQL cases, backup and Linear behavior. Update validation, uptime and Grafana guidance.
- [x] 2.6 Update Velero recovery and backup-store instructions for independent offline rendering. Rehearse exact selective commands in a clean export with fake apply, including failed second render, incompatible tool and stale output. Verify the allowlisted resources only.

## 3. Integration and deployment

- [x] 3.1 Refresh master and compare all old and new selected resources, including unchanged Helm inputs, storage, policy and alert compatibility. Rehearse rollback offline. Run task fmt, task check, wiki and strict spec validation. Check monthly review, wiki log, staged and ignored files and full PR scope.
- [ ] 3.2 Deliver the conversion in a separate protected PR after reconfirming selector adoption. Verify the merged tree, root and child revisions, ownership, 22 payloads, pod health, PVC bindings, ESO, Grafana provisioning, targets and latest backup history. Record limitations and rollback order. Remove temporary artifacts and verify a clean checkout.

## Workflow follow-up

- Sync the predecessor before these deltas. Archive after rollout verification and validate the resulting main specs.
