# GitHub drift detection

Purpose: report changes to the five public repositories without applying them.
Status: current. Reviewed against: `3bb028db` and this revision.

## Provision before deployment

Create a dedicated Password item `github_drift` in the Homelab vault with
three concealed fields. Keep these credentials separate from Renovate,
Release Please and the operator's OpenTofu keys.

- `access_key_id` and `secret_access_key` come from a read-only B2 application
  key restricted to the [state bucket](../../../../terraform/main.tf).
  Allow listing and reading files. The S3 backend also lists workspace
  prefixes. Inspect the [B2 capabilities](https://www.backblaze.com/docs/cloud-storage-application-key-capabilities)
  before issuing the key. Deny writes and deletes.
- `github_token` is an expiring fine-grained token for the five
  [managed repositories](../../../../terraform/github/repositories.tf).
  Start with read-only Administration, Actions, Code scanning alerts, Contents,
  Environments, Metadata and Pages access. Use [GitHub's permission reference](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens)
  to diagnose denied reads. Verify a clean run before retiring an old token.

The read key exposes the entire shared state object, including non-GitHub
data. Treat the job and its credentials accordingly. The job receives no
Cloudflare or Tailscale login, Kubernetes API token or persistent volume.
Keep the state, plan and provider diagnostics out of logs and PRs.

## Operation

The [daily CronJob](../../../../apps/selfhosted/github-drift/values.yaml)
runs in `selfhosted` after the Renovate window. A credential-free init
container fetches public `master`, prints its commit and copies the OpenTofu
executable into an emptyDir. The audit container initializes the locked
providers and reads the default workspace. Its [targeted plan](https://opentofu.org/docs/cli/commands/plan/)
refreshes only `module.github` without acquiring a write lock, saving a plan
or applying changes. A concurrent apply can give a transient result.
Use a full `task tf:plan` from current master before deciding on remediation.

The [audit](../../../../apps/selfhosted/github-drift/scripts/audit.py)
expects all five repository refreshes. It also checks immutable release
settings for the two publishers, active CodeQL workflows or default setup,
and the latest successful master analysis per expected language within
14 days. A failed latest analysis overrides older successes. A feature
branch scan does not count. The check covers the release setting. Individual
asset verification belongs to each publisher's release workflow.

The audit compares the mounted Renovate repository list with the same five
names. Grafana watches the last successful run of both CronJobs. A successful
Renovate Job alone cannot prove each dependency lookup worked. Inspect its
`Repository finished` records for individual results. When onboarding a repo,
update OpenTofu, the [Renovate configuration](../../../../apps/selfhosted/renovate-operator/values.yaml)
and the audit's language inventory together.

## Verify and recover

After Argo CD sync, check secret delivery and run a one-off check when no
scheduled Job is active. The new Job gets its own name and does not advance
the CronJob's last successful timestamp.

```sh
kubectl -n selfhosted get externalsecret github-drift
kubectl -n selfhosted get cronjob github-drift renovate-home-ops
job=github-drift-check-$(date +%s)
kubectl -n selfhosted create job --from=cronjob/github-drift "$job"
kubectl -n selfhosted logs -f "job/$job" -c audit --pod-running-timeout=5m
kubectl -n selfhosted get job "$job"
```

Confirm success for OpenTofu, Renovate and each repository. A failed read
also fails the Job. Inspect the `source` container for checkout failures,
the ExternalSecret for missing fields and the token permissions for denied
reads. Resolve confirmed drift through a reviewed change or restore the
approved settings. Recheck after recovery. No state restore is needed for
a lost audit Pod. To retire the audit, remove the alert expectation together
with the application and revoke only its dedicated credentials.

## Sources

- [ExternalSecret fields](../../../../apps/selfhosted/github-drift/manifests/github-drift.externalsecret.yaml)
- [Audit ConfigMap](../../../../apps/selfhosted/github-drift/manifests/github-drift.configmap.jsonnet)
- [Grafana alert rules](../../../../apps/platform-system/grafana/alerting/rules.yaml)

## Related pages

- [Terraform ownership](../../architecture/terraform.md#github-ownership)
- [Renovate](renovate-operator.md)
- [Monitoring](../../architecture/uptime.md)
- [Credential rotation](../../operations/secrets-maintenance.md)
