## Implementation

- [ ] Reproduce the gaps with isolated MetricsQL fixture data.
- [x] Derive scrape and Argo CD inventories from repository configuration and check for drift.
- [x] Fix scrape, Argo CD and backup rules while retaining the existing evaluation windows.
- [x] Update the uptime, Grafana and Argo CD wiki pages and log the change.
- [ ] Run targeted regression and repository checks.

The offline provisioning regression reproduced the original backup behavior.
The synthetic MetricsQL scenarios are ready to run with `vmalert-tool`. The
sandbox blocked the binary download and dependency registry access.
