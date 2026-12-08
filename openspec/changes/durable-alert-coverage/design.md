## Design

Generate constant MetricsQL inventories from VictoriaMetrics static targets, opted-in Service values, Argo CD application descriptors and the root Application. Check generated output for drift offline. The backup policy keeps its existing four CronJobs and 30-hour age limit.

The scrape rule owns controller and kube-state-metrics outages, with the existing two-minute pending window. Dependent rules show No Data during shared outages and suppress those redundant notifications. Fresh suspension data takes precedence. Per-application and per-CronJob failures keep the existing 15-minute pending window.

## Scope

The three dashboards and probe failure/recovery hysteresis keep their existing behavior. Verification uses isolated synthetic input.
