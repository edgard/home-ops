# Secrets and credentials

Purpose: explain 1Password value ownership, operator access and Kubernetes delivery.
Status: current. Reviewed against: `aceee851` and this revision.

The `Homelab` vault holds one item per workload or operator credential. Use
the item name referenced by its consumers and use the concealed field named by the consumer. Most items use `value`; backup items use named credential and password fields. Optional notes belong on the same item. Terraform and the
Tailscale router read the same OAuth client secret.

| Consumer | How it gets its inputs |
| --- | --- |
| Talos and OpenTofu | The operator signs in to the native 1Password CLI. Task uses `op run` with the Talos, platform or Terraform references required for that command. Cluster creation reads only the Talos identity. The combined cluster scope remains available for an explicit credential check. |
| Platform bootstrap and token rotation | The platform scope reads `ESO_OP_SERVICE_ACCOUNT_TOKEN` from `op://Personal/_home-ops-eso/token`. Ansible provisions the token in `platform-system/onepassword-credentials`. |
| Kubernetes workloads | ESO uses its read-only service account and the `onepasswordSDK` provider in `onepassword-store`. Direct ExternalSecrets address the named item and field in Homelab. |

The service account can read every item in Homelab, including credentials
used only by operators. Its token lives in the operator's Personal vault outside
that grant. The 1Password store restricts which namespaces can use it. Every
namespace admitted to that store can request fields from the same vault.

Direct ExternalSecrets refresh every six hours. Use `task secrets:refresh` for
a rotation or an immediate reconciliation check. The [maintenance runbook](../operations/secrets-maintenance.md)
covers service account access, token replacement and recovery.

[Hermes](../apps/selfhosted/hermes.md) receives its own OpenAI project key,
private Webapp credentials and Telegram identity. [T3](../apps/selfhosted/t3.md)
receives a repository-scoped GitHub credential. Pairings, refreshed Codex
and MCP grants, and browser cookies persist on their respective app volumes.
Treat restores as copies of signed-in devices. Review and revoke stale sessions
before enabling network access. The [T3 issuer](../../../apps/selfhosted/t3/manifests/t3-internal.issuer.yaml)
keeps its signing key in a separate Secret. Only its public certificate is
projected into the Hermes init container.

## Sources

- [Operator tasks](../../../Taskfile.yaml) and [scoped CLI references](../../../ansible/roles/cli_secrets/files)
- [1Password ClusterSecretStore](../../../apps/platform-system/external-secrets/manifests/onepassword-store.clustersecretstore.yaml)
- [Platform bootstrap](../../../ansible/roles/platform/tasks/external_secrets.yml) and [reconciliation](../../../ansible/roles/platform/tasks/verify_secrets.yml)
- [Terraform provider wiring](../../../terraform/main.tf)

## Related pages

- [Secrets maintenance and recovery](../operations/secrets-maintenance.md)
- [Talos bootstrap](talos-bootstrap.md)
- [Terraform](terraform.md)

Refresh checks the committed field mappings and template before requesting a
new version. When the target name is omitted, the Secret shares the
ExternalSecret name. Verification requires nonempty template outputs or,
for direct mappings, each declared key.
