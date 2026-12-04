# External Secrets

Purpose: deliver 1Password values as Kubernetes Secrets consumed by the homelab.
Status: current. Reviewed against: `bcbbe16f` and this revision.

## Dependencies

During foundation bootstrap Ansible provisions `platform-system/onepassword-credentials`
and installs ESO. The controller reads the token to connect to the 1Password
service through the SDK. Bootstrap waits for the `onepassword-store` readiness
condition before handing workloads to Argo CD.

## Data and recovery

1Password holds the original values and the operator's copy of the service
account token. Recreate the store and refresh its targets after recovery. Keep
the previous Bitwarden credentials, store, SDK server, and its TLS resources
available on the existing cluster throughout the migration rollback window.

## Networking and monitoring

The controller needs outbound access to 1Password. The chart values declare no
routed application endpoint. On a stale target, check store readiness, the
ExternalSecret refresh time and the service account's rate-limit usage.

## Operational note

The shared store allows the namespaces in its conditions to read Homelab.
The home-automation Restic job gets a Kubernetes copy through its restricted
reader. `task secrets:refresh` forces the direct ExternalSecrets to reconcile,
checks their targets, then refreshes the relay. The
[runbook](../../operations/secrets-maintenance.md) covers token replacement and rollback.

## Sources

- [App metadata](../../../../apps/platform-system/external-secrets/app.yaml)
- [Helm values](../../../../apps/platform-system/external-secrets/values.yaml)
- [1Password store](../../../../apps/platform-system/external-secrets/manifests/onepassword-store.clustersecretstore.yaml)
- [Reconciliation tasks](../../../../ansible/roles/platform/tasks/verify_secrets.yml)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Secrets](../../architecture/secrets.md)
