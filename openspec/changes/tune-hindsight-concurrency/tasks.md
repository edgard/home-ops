## 1. Configuration and documentation

- [x] 1.1 Set the global and consolidation limits to 5 and 4 in `apps/selfhosted/hindsight/values.yaml`, keeping Retain at 1 and Reflect at 2.
- [x] 1.2 Confirm the rendered diff changes only those two API environment values.
- [x] 1.3 Document shared capacity and idle rollout and rollback in `docs/wiki/apps/selfhosted/hindsight.md` and record the intent in `docs/wiki/log.md`.

## 2. Rollout and live acceptance

- [ ] 2.1 Before merge, park all submitters. For rollout or rollback, verify through outgoing worker exit that read-only database aggregates across all banks show no pending, processing or claimed work. Hold on uncertainty or new work.
- [ ] 2.2 Before resuming, verify Argo CD is Synced and Healthy, one API is ready, the database pod and both PVC bindings are unchanged, and effective limits are 5 global, 4 consolidation, 1 Retain and 2 Reflect.
- [ ] 2.3 Resume submissions and confirm queue progress without increased throttling or stalled work. On regression, revert only global to 4 and consolidation to 1 by PR under the same idle gate and repeat acceptance with the restored limits.
- [ ] 2.4 Archive the change to update the canonical Hindsight spec only after successful rollout and live acceptance.
