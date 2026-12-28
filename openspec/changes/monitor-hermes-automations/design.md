# Design

## Context

`apps/platform-system/grafana/alerting/rules.yaml` already defines `hermes-health`. Its shared `*confirmed` condition fires above 1 after five minutes and clears below 1. The existing generic Telegram template groups by instance.

## Decisions

- Add an isolated branch to query A. Gate its entire output on a literal Git setting defaulting to off. Seed the enabled branch with `target("hermes-automation")` so it exists before any sample. Leave existing result branches untouched.
- Match complete label sets against fixed vectors before aggregation or `on()` joins. Pair each latest value with its sample timestamp. Use a lookback just over 150s and explicit inclusive age comparisons to retain the left boundary. Check event times separately against evaluation time.
- Count presence independently of values. Accept the four automation series or existing guest boot and gateway series with only `instance="hermes"`, or filesystem availability with that instance and only `mountpoint="/"` or `"/srv/projects"`. Exclude export, host and route evidence.
- Apply the existing `suspended and on() ksm` override first. Otherwise return 1 for silence, 0 for complete success or 2 for any defect. Project only the fixed target. Keep notification configuration unchanged.

## Risks and operation

An independent one-minute user timer reports over the existing internal VictoriaMetrics import path. A heartbeat shows scheduler activity. It cannot prove every job ran, and a later success can hide a missed run. A failed push may itself prevent delivery of the flag.

Before separate enrollment, verify timer cadence, exact labels, ages and push status privately. After enrollment check the single target and confirmation in Grafana. To roll back, revert enrollment in Git and verify the target disappears while existing checks continue.
