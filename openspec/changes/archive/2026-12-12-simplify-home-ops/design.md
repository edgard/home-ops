# Design

## Context

At `660fe09b`, 46 applications use one ApplicationSet and 31 use app-template. Argo tracks master with prune and self-healing. A child can see new files before its source definition updates. Ansible exports committed apps and argocd inputs into a private directory. Validation renders the full fleet while a cold rebuild pulls a smaller set. See [proposal](proposal.md).

## Goals / Non-Goals

**Goals**

Keep each application understandable in its own directory. Keep lifecycle decisions in their owning role and independently check the resulting manifests. Preserve the single-node operator experience, bounded recovery dependencies and existing automated update paths.

**Non-Goals**

No new top-level package, central sources tree, custom chart, generic dispatcher, values merger or change to Argo source selection. No redesign of storage, retention, alert semantics, provider versions, application identities or secret references. No deployment, real notifications, production recovery rehearsal or backend mutation during this work.

## Decisions

### 1. Share classification and compare independent inventories

Keep claim discovery in the platform role's claims.py. Separate pure classification from chart fetching so validation can load it through the production module loader pattern without importing pytest. Accept an explicit source root. Key resources by effective namespace and name. Reject collisions before building dictionaries. Distinguish managed default or zfs-appdata claims from the two validated static bindings media/media and backup-system/backup-store. Explicitly empty storageClassName is not a request for the default class.

Scan the same raw YAML paths as Argo. Keep the existing bounded app-template candidate discovery for recovery. Include supported raw managed PVCs in its desired set. Reject unexpected selectors, prebinding, sources, non-filesystem modes, unsupported access modes and implicit claim templates before fresh provisioning. Preserve existing restored handle exceptions backed by independent evidence.

Validation evaluates the recovery selection against the already rendered charts and raw resources, then independently enumerates every PVC and claim template across all apps. Compare managed identities and binding-relevant specifications and check both Velero schedules. This catches omissions without making recovery download all charts. Retain the namespace, writer fence and B2 descriptor enrollment checks.

### 2. Keep orchestration and safety boundaries visible

Use component-aware POSIX path overlap on mounted host paths, resolving literal subpaths and conservatively treating unresolved writable overlap as unsafe. Inspect regular, init and ephemeral mounts and controller templates. Preserve the existing read-only policy and terminal workload exemptions. This inventory check cannot prove the absence of arbitrary host writes.

Keep mutations in Ansible. Scope module defaults to identical connection settings. Fold only forwarding tasks with no independent safety or cleanup role. Extract pure predicates into existing filters, separating GitOps ownership from credential delivery. Keep physical checks, temporary consumer cleanup and UID-guarded lock release explicit. Split storage verification by evidence type. Reuse Talos validation without removing checks before mutation.

First release verifies authorization, captured revision, hardware and context, takes the lock, checks root ownership and fences writers before and after storage verification. Recheck remote master immediately before applying root. For first release require either explicit empty-site selection or absolute-path recovery evidence, never both. Reject ambiguous identity or mode before creating claims or starting workloads. Verify all root revisions, ApplicationSet UID and expected child ownership, then reread all three before accepting. Keep existing-root handling separate. Bound handoff and secret verification independently at 300 and 600 seconds. Start each budget once at entry to its verification phase. Use monotonic elapsed time for retry budgets and UTC wall time for ESO freshness. Cap requests and sleeps at remaining time and reject late success.

### 3. Compare credential intent without recording secrets

Normalize the committed and live store, target, key mappings, conversion and decoding defaults, template engine, data and relevant target options. Resolve a missing target name to metadata.name in both the committed and live objects. Reuse that effective name for diagnostics and the namespace-scoped Secret lookup. Both backup-workstations and backup-workstation-sources omit spec.target, so accessing it directly breaks verification. Derive keys from template outputs when present and from spec.data otherwise. Compare unordered mappings by key after duplicate detection. Reject unsupported forms. Verify the patch response against the same intent. Check provider bytes for emptiness in memory and return only the Git values required by existing callers. Retain scoped Git-only operations and the single-vault check.

Keep redaction around API results and report only resource identity and failed stage. Verify UID, generation, force-sync annotation, changed synced version, Ready and refresh time. Require populated expected keys after decoding. A populated templated file alone cannot prove its contents are correct. Preserve resource-version-conditional token replacement, client renewal and verified rollback only on the original Secret with an attributable token.

### 4. Keep deployable files stable

Keep native sources beside each app in scripts, config, dashboards or alerting. Declare each generated ConfigMap's namespace, name, output and explicit key-to-file map in an app-local assets.yaml outside manifests. Discover declarations beside app.yaml. Resolve inputs within the app except for the reserved media shared script. Restrict writes to declared local ConfigMaps, reject duplicate keys and outputs, preserve metadata, and never overwrite unrelated files.

Use kubectl create configmap with explicit file keys, client dry-run and JSON output in an isolated environment. Strip volatile metadata, preserve text bytes including final newlines and serialize stable YAML with an ownership comment. Compare all outputs before writing changed files atomically. Use a compatible pinned client in CI. Keep generation independent of cluster access, Helm and provider credentials. Native runtime Kustomize and Helm layering would require coordinating old and new Application definitions at merge.

Format native sources first, update Grafana inventories, generate outputs and verify formatter convergence. Keep the existing inventory entry point delegating to the same sequence. Test programs from their source files and verify generated payload parity independently. Preserve existing mounts and modes, including extensionless shell keys and alert notification templates.

### 5. Keep media startup independent

Use apps/media/_shared/verify-media.sh for Bazarr, Jellyfin, qBittorrent, Radarr, Sonarr and Unpackerr. Reserve only that directory in application discovery. Generate a distinct stable ConfigMap per app. Give only verify-media a read-only mount of the script, invoke it with the existing shell error behavior and retain both boot and mount checks. Use an earlier sync wave than the workload. Retain existing automatic Reloader annotations and add targeted ConfigMap reload annotations to the other four controllers. Verify each rendered Deployment watches its own ConfigMap. Keep all Helm values hand-maintained and image pins independently editable.

### 6. Keep verification and operator interfaces small

Keep validation flat. Separate Helm invocation from Kubernetes orchestration, preserving private homes, retry budgets, target capabilities, external CRDs, schema conversion, Pluto and sanitized diagnostics. The test job derives the release tag before the VictoriaMetrics image digest and verifies the official testing archive and checksum before exporting VMALERT_TOOL. Fail on missing tooling or skipped scenarios in CI. Keep local offline execution optional for these scenarios. The six baseline fixtures exercise two missing scrape targets, controller scale-to-zero behavior, missing application metrics, paused-controller suppression and backup suspension, lateness and recovery. Add distinct cases for unexpected controller loss, a Suspended Application and repeated unsuccessful runs aging past the last-success threshold. Preserve the difference between stale success and an immediate failure alert. Check collected and executed scenario identities so an empty selection cannot pass.

Retain public tasks, aliases, arguments and safeguards. Factor repeated internal invocation and verified tool installation only when semantics match. Keep Tailscale addresses in Terraform locals with identical route prefixes, ACL destinations and DNS. Preserve resource addresses, B2 backend, provider lock, scoped environment and private temporary plans.

## Risks / Trade-offs

- Generated copies can diverge → require read-only drift checks, repeat generation after formatting and simulate Renovate edits.
- Shared code can hide shared mistakes → compare independent full renders and synthetic counterexamples.
- ConfigMap mounts change Pod templates → explicitly budget six Recreate rollouts, verify mount order and report single-node interruption risk before merge.
- Successful static checks cannot establish recoverability → report read-only observations separately and disclose the absence of a full restore.

## Migration Plan

Use one draft PR with the commit sequence in [tasks](tasks.md). Compare fresh master and candidate with identical inputs. Block unexplained diffs. Before editing, capture read-only live evidence separately from the rendered comparison. Record unavailable checks as limitations. Verify old Argo source selectors against the candidate tree, including newly colocated YAML, and ensure the previous tree works unchanged on revert. Verify declared outputs and all source reads before publishing any file. The implementation ends at review. Immediately before any authorized merge, refresh master, repeat parity and gate checks and verify that original inputs can be restored. After separately authorized merge, observe root and child sync, media startup, PVC identities, credentials, dashboards and scheduled backups. For regressions, halt further rollout and prepare a revert PR restoring prior sources and generated files together. Confirm original inline verification returns before removing any still-referenced ConfigMap. Never reset storage or rotate credentials as a code rollback.
