# Proposal

## Why

Grafana currently forwards alerts to an issue tracker alongside Telegram.
Retiring this integration removes an outbound path and the workload's need
for a dedicated credential.

## What Changes

- **BREAKING** Stop creating and updating Linear issues from Grafana.
- Remove the webhook, persisted receiver, relay and dedicated secret delivery.
- Preserve Telegram, rule evaluation, notification timing and suppression.
- Leave the upstream credential, account, project and issues untouched.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `application-assets` retains dashboard and notification compatibility while retiring issue delivery.

## Impact

Grafana restarts with a smaller pod. Argo CD prunes the relay resources.
The Grafana runbook and offline checks change with the deployment.
