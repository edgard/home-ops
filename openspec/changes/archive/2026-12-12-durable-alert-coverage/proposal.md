## Why

Expected scrapes and individual application metrics can disappear while Grafana reports normal. Backup telemetry loss also needs a visible coverage signal.

## What Changes

- Generate scrape and application identities from Git configuration.
- Report absent input and give shared scrape outages a single notification owner.
- Preserve pending windows and deliberate pauses.

## Capabilities

### New Capabilities

- `alert-coverage` for detecting missing monitoring input.

### Modified Capabilities

None.

## Impact

Grafana provisioning, offline validation and the monitoring wiki.
