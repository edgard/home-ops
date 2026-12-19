# Design

## Context

The webhook and Telegram share a contact point. Grafana persists its
receivers in SQLite, so removing the relay alone can leave a broken webhook.

## Goals / Non-Goals

Keep rule evaluation, Telegram delivery and policy intact. Exclude changes
to external accounts, credentials, projects and issues.

## Decisions

Remove the webhook by UID during provisioning. Preserve the contact point,
the policy that selects it and the earlier Slack deletion. Remove the sidecar,
mount and dedicated ConfigMap together. Check for other consumers before
withdrawing the ExternalSecret. Let Argo prune it and Kubernetes collect its
owned Secret. No vault operation is necessary.

## Risks / Trade-offs

The single replica restarts during rollout. Compare the provisioned receiver,
rules, policy and mute timings before and after. Render synthetic messages
locally so verification cannot notify a recipient. A reviewed revert must
restore the relay and credential delivery together and resumes issue writes.
