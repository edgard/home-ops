# Tasks

## 1. Implementation and documentation

- [x] 1.1 Add the isolated, explicitly disabled branch to `hermes-health` in `apps/platform-system/grafana/alerting/rules.yaml`. Keep enrollment for a separate reviewed change.
- [x] 1.2 Update the uptime, Grafana, VictoriaMetrics and Hermes wiki pages. Cover privacy, missed jobs, timer and sample checks, Grafana diagnosis, enrollment and rollback. Update `docs/wiki/log.md` and check monthly review status.

## 2. Temporary verification

- [x] 2.1 Exercise the rendered query offline with pinned `vmalert-tool` and temporary synthetic fixtures outside the checkout. Compare disabled and enabled copies with and without samples. Check exact and just-over age limits, zero and future times, nonzero flags, wrong and extra labels, never-seen inputs and multiple defects.
- [x] 2.2 Verify each reporter alone, failing guest values, total silence, corroborated hold and loss of either witness. Check one fixed output, unchanged existing results, thresholds, five-minute delay and generic Telegram route. Rehearse withdrawal and remove fixtures and renders.
- [x] 2.3 Run strict change validation, `task test -- validation/test_wiki.py`, `task fmt` and `task check` before committing. Review diff and ignored files. Record sanitized commands, results and Wiki review in the implementation PR.

## 3. Operator acceptance (separate change)

- [ ] 3.1 Verify the timer and four signals before requesting enrollment. After separate approval, check the deployed rule, controlled firing, recovery notification and rollback. Offline replay is not delivery evidence.
