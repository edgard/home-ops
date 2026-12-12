# Proposal

## Why

This repository maintains 22 standalone ConfigMaps across 16 applications. Eleven duplicate native files in generated YAML and eleven embed their payloads directly. One convention would let contributors edit a script or dashboard once and review exactly what changed.

## What Changes

- Use Argo CD's built-in Jsonnet support for every standalone file-backed ConfigMap. Keep plain YAML for other resources and leave chart-managed ConfigMaps alone.
- Keep native files beside their application. Place the one shared script at `apps/media/scripts/verify-media.sh` while retaining six independent consumers.
- Replace the custom ConfigMap generator, nine declarations and committed output copies with explicit literal file imports. Keep the two derived Grafana inventory sections and their drift checks.
- **BREAKING** Direct references to standalone ConfigMap YAML files must switch to rendering the selected manifest. Provide the matching offline renderer and update recovery procedures before removing those paths. Keep public Task names.
- Expand Argo selection first. Confirm adoption before replacing any YAML under automated pruning.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `application-assets` — Replace committed export generation with reproducible file imports, safe selection and independent recovery rendering.
- `repository-validation` — Validate the effective mixed manifest set, source layout and remaining derived inventory without writing to the checkout.

These capabilities are defined by the merged but unarchived `simplify-home-ops` change. Its baseline must be synced or archived before integrating these deltas into the main specs. Leave `durable-alert-coverage` independent.

## Impact

Affects the apps ApplicationSet, native assets, contributor and recovery tooling, CI, validation and wiki references. No new cluster component, chart migration, storage change, credential operation or change to monitoring policy. Two ordered releases preserve existing ownership on a self-healing cluster.
