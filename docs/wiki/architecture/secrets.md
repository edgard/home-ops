# Secrets and credentials

Purpose: explain 1Password value ownership, operator access and Kubernetes delivery.
Status: current. Reviewed against: `bcbbe16f` and this revision.

The deployment targets one 1Password vault, `Homelab`. Each source record has
its own item, named for the original key, with a concealed field named `value`.
Notes belong on the same item. A shared credential such as the Tailscale OAuth
client secret has a single item for both Terraform and the router.

| Consumer | How it gets its inputs |
| --- | --- |
| Talos and OpenTofu | The operator signs in to the native 1Password CLI. Task uses `op run` with the Talos, platform or Terraform references required for that playbook. Cluster creation uses the Talos and platform scopes together. |
| Platform bootstrap and token rotation | The platform scope reads `ESO_OP_SERVICE_ACCOUNT_TOKEN` from `op://Personal/_home-ops-eso/token`. Ansible provisions the token in `platform-system/onepassword-credentials`. |
| Kubernetes workloads | ESO uses its read-only service account and the `onepasswordSDK` provider in `onepassword-store`. Direct ExternalSecrets address `<item>/value` in Homelab. |
| Home automation backups | A namespace-restricted Kubernetes store relays two fields from `selfhosted/restic-credentials` after the upstream Secret refreshes. |

The service account can read every item in Homelab, including operator and
unreferenced records. Its token lives in the operator's Personal vault outside
that grant. The 1Password store restricts which namespaces can use it. Every
namespace admitted to that store can request fields from the same vault.

Direct ExternalSecrets refresh every six hours. Use `task secrets:refresh` for
a rotation or an immediate reconciliation check. The staged migration retains
the existing Bitwarden store and its dependencies for rollback until the
verification window closes. The [maintenance runbook](../operations/secrets-maintenance.md)
covers the acceptance criteria and retirement.

## Sources

- [Operator tasks](../../../Taskfile.yaml) and [scoped CLI references](../../../ansible/roles/cli_secrets/files)
- [1Password ClusterSecretStore](../../../apps/platform-system/external-secrets/manifests/onepassword-store.clustersecretstore.yaml)
- [Home automation relay](../../../apps/home-automation/home-automation-backup/manifests/restic-credentials.externalsecret.yaml)
- [Platform bootstrap](../../../ansible/roles/platform/tasks/external_secrets.yml) and [reconciliation](../../../ansible/roles/platform/tasks/verify_secrets.yml)
- [Terraform provider wiring](../../../terraform/main.tf)

## Related pages

- [Secrets maintenance and recovery](../operations/secrets-maintenance.md)
- [Talos bootstrap](talos-bootstrap.md)
- [Terraform](terraform.md)
