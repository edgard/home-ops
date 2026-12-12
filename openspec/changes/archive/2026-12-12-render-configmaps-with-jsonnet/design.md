# Design

## Context

At `fb477626`, the apps ApplicationSet discovers 46 children via `apps/*/*/app.yaml`. The app directory source selects 71 app manifest files. The other sources supply Helm, values and optional external CRDs. Pruning and self-healing are automatic. The discovery loop, root Application and child Applications can observe different commits temporarily.

The preliminary offline comparison used go-jsonnet v0.22.0, matching the inspected Argo CD v3.6.6 dependency. All 22 ConfigMaps matched. That exercise used the previous shared directory and temporary files. Repeat against the final paths, actual toolchain and current master. The [directory reader](https://github.com/argoproj/argo-cd/blob/v3.6.6/reposerver/repository/repository.go#L2008-L2053) evaluates selected Jsonnet files alongside YAML. Verify this behavior again on upgrades.

## Goals / Non-Goals

**Goals**

- Use one consistent source convention for all standalone ConfigMap payloads. Keep every deployable object visible in its application and every native file reviewable.
- Preserve offline recovery, automatic sync, independent releases, operator commands and the existing serial quality gate.

**Non-Goals**

- No Kustomize, additional Application source, plugin, custom template library, change to app charts, secret delivery or recovery order. Leave chart-owned CoreDNS and blackbox-exporter configuration alone.
- No live recovery, forced sync, test notification, backup trigger or infrastructure mutation to demonstrate parity.

## Decisions

### Select only explicit manifest files

Extend only the third source's directory include to `{manifests/*.yaml,manifests/*.yml,manifests/*.configmap.jsonnet}`. Keep recursion, existing raw YAML, application discovery, project and destination, values references, source order, external CRD filters and sync policies intact. Restrict Jsonnet to one explicit v1 ConfigMap per file. This keeps Ansible's YAML-only claim and ExternalSecret inventories complete. Reject misplaced or unsupported entry points in validation. Test actual Argo glob semantics, including nested paths.

The Helm file parameter experiment depended on chart-specific options, added labels and failed on Grafana template syntax. Kustomize matched payloads but would add composition files and alter source selection. A small literal Jsonnet object per ConfigMap avoids both the chart coupling and a second asset declaration.

### Use the narrowest owner

Keep the existing filename stem under `manifests/`. Use literal metadata and explicit data keys mapped to relative `importstr` files. Keep `scripts/`, `config/`, `dashboards/` and `alerting/` beside the owning app's values. Use conventional file extensions even for extensionless mounted keys. Do not introduce a generic assets directory. A manifest at `apps/media/bazarr/manifests/bazarr-verify-media.configmap.jsonnet` imports `../../scripts/verify-media.sh`. Reserve only category-level `scripts/` for shared programs. No implicit application, `_shared`, sibling imports, computed configuration or shared runtime ownership.

| Category | Application and ConfigMaps |
| --- | --- |
| backup-system | backup-checks, backup-store (backup-store-scripts), velero (velero-node-agent and velero-appdata-policy) |
| home-automation | homeassistant (homeassistant-config) |
| kube-system | storage-maintenance (storage-maintenance-scripts) |
| media | bazarr, jellyfin, qbittorrent, radarr, sonarr and unpackerr (each owns its own verify-media map), recyclarr (recyclarr-config) |
| platform-system | grafana (alerts, dashboards, datasource, linear and provider), node-exporter (node-exporter-web), victoria-metrics (victoria-metrics-scrape) |
| selfhosted | samba (samba-config and samba-storage-check) |

Extract existing parsed strings as UTF-8 bytes before formatting. Preserve the presence or absence of final newlines and literal Grafana templates. Apply narrow formatter rules for native payloads where required. Keep executable modes on mounts, wave -1 on all six media maps, four targeted reload annotations and two existing automatic reloads. A representation-only change should leave pod templates unchanged.

### Render once per validation pass

Use the release-matched go-jsonnet executable locally, in CI and in a pre-provisioned offline recovery kit. Pin and verify tool provenance, document the supported macOS and Linux setups and compare the engine with the repo-server version when it changes. Give the check the same bounded execution, isolated workspace and sanitized failures as Helm. No network or credential access is needed for ConfigMap rendering.

The standalone CLI lacks Argo's repository confinement. Before evaluating, restrict inputs to a literal object with static relative text imports. Validate with a syntax-aware restriction or a constrained literal grammar that rejects anything else. Reject absolute paths, symlinks, untracked files, invalid text, binary imports, external variables and code imports. Resolve canonical destinations against the app's native directories or its category scripts. Disable ambient search paths and stage only validated files in their relative locations. Do not rely on prefix matching or a post-render content check for confinement.

Collect rendered JSON in the private validation workspace. Feed it alongside unchanged raw resources to schema export, kubeconform, Pluto, resource checks and Velero coverage in `validation/data.py`. Preserve the existing single serial Helm pass. Detect collisions with raw and chart resources by group, kind, effective namespace and name. Verify literal imports match output bytes. Keep CI validation independent of credentials and avoid writing generated files into the working tree.

### Retain only meaningful generation

Remove `validation/assets.py`, its nine declarations and ConfigMap output logic. Keep `task generate` and `python -m validation.alert_inventory` as equivalent updates of the two inventory sections in native Grafana rules. Derive scrape expectations from native VictoriaMetrics configuration. Compute and validate both sections before replacing the rules file. Keep `task generate:check` read-only for inventory and assets, including from `task check`. Avoid rendering twice in a full gate by separating the inventory and manifest phases internally. Keep Format, Lint, Tests and Quality Gate, including mandatory MetricsQL case identities and JUnit. Supply the renderer wherever invoked. Drop the generation-only kubectl CI install once unused, preserving operator prerequisites.

### Recover from the verified revision

Prepare all affected maps for each recovery step in a fresh private directory using the same offline renderer and import boundaries. Verify successful exit, one object per file, expected kind, namespace, names and complete keys before applying anything in that batch. Use separate files and the existing context-bound kubectl helper. Never pipe partial output straight into apply. Preserve the separate snapshot class, static storage and ExternalSecret stages. Keep the gateway's private Helm subset and all writer restrictions. Validate the actual runbook commands with fake apply and a clean source export, including missing binaries and a failed second render.

## Risks / Trade-offs

- A changed shared file sits outside each application's path. Verify refresh behavior for that path and any manifest path hints, including an isolated shared-only edit. Keep existing working pods if the renderer fails and investigate before continuing.
- A renderer introduces an offline prerequisite. Cache and verify it before a recovery window. Confirm a fresh checkout can satisfy all imports without Git metadata using the verified export as its trust boundary.
- Custom validation can grow into another generator. Keep policy limited to supported inputs and output checks. Delegate evaluation to the native engine. Avoid permanent migration inventories or comparison fixtures.

## Migration Plan

1. **Compatibility release.** Validate the old selector with current YAML and the expanded selector against both trees. Publish the expanded selector with compatible checks while retaining every YAML producer. Verify the root and all expected children at the compatibility revision, actual child selectors, ApplicationSet ownership and rendering support. Block on unknowns, exclusions, disappearing resources or unexpected changes.
2. **Conversion release.** Refresh master, repeat parity and inspect the planned diff for orphaning and duplicate producers. Commit native files, replacement manifests, tooling and recovery instructions together. Deliver as a separate PR only after the first gate. Never publish both producers or an intermediate commit to master. Recheck all application revisions and resources after automatic reconciliation.
3. **Rollback.** Revert the conversion as a unit under the expanded selector. Confirm YAML ownership, complete resource inventories and recovery commands before optionally reverting the selector release. During partial convergence keep the expanded selector and stop further changes. No storage reset, pruning workaround or credential rotation.

The predecessor's completed deltas are the basis for the two modified headings. Integrate `simplify-home-ops` into the main specs first during the separately authorized spec lifecycle, then check for intervening edits before syncing this change.
