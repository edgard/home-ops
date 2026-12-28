# Proposal

## Why

A responsive Hermes gateway and healthy disks can coexist with a stalled scheduler or overdue automation. Operators need one independent warning without a duplicate page when the guest goes silent.

## What Changes

- Plan a default-off `hermes-automation` target in Grafana's existing `hermes-health` rule. Only a separate reviewed Git change may enroll it.
- Evaluate four content-free signals from an external user timer. Reuse guest maintenance suppression, five-minute confirmation and generic Telegram delivery.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `alert-coverage` gains optional Hermes automation coverage, including missing first reports.

## Impact

Future changes are confined to the Grafana rule and existing operator documentation. Enrollment, reporter code, deployments, credentials, recipients, backups and changes to other alert behavior are out of scope.
