# Tasks

## 1. Bound the removal

- [x] 1.1 Check Git, ExternalSecret mappings, ownership and workload references for other consumers. Compare Grafana health and read-only provisioning with the base revision.
- [x] 1.2 Remove the webhook by UID, sidecar, mount, script, dedicated resources and relay-only tests. Compare the rendered differences and locally render synthetic Telegram messages against both revisions.
- [x] 1.3 Update the Grafana, uptime and agent workflow wiki pages and log. Document verification and rollback and run the wiki checks.

## 2. Verify integration

- [x] 2.1 Run strict OpenSpec validation, task fmt and task check. Review the final changes for scope and sensitive content.

## Workflow follow-up

- Archive the completed change and verify the resulting spec.
- Use the normal PR gate and approval process. After rollout repeat the read-only checks, confirm pruning and compare local renders without sending alerts.
