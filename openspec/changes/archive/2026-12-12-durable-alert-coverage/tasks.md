## Implementation

- [x] Reproduce the gaps with isolated MetricsQL fixture data.
- [x] Derive scrape and Argo CD inventories from repository configuration and check for drift.
- [x] Fix scrape, Argo CD and backup rules while retaining the existing evaluation windows.
- [x] Update the uptime, Grafana and Argo CD wiki pages and log the change.
- [x] Run targeted regression and repository checks.

The offline provisioning regression reproduced the original backup behavior.
All nine MetricsQL cases passed with the release-matched runner. A separate
75-minute absence simulation verified that the scrape rule reports missing
kube-state-metrics while backup input shows No Data. The full gate passed.
