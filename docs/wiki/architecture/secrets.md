# Secrets and credentials

Purpose: explain 1Password value ownership, operator access and Kubernetes delivery.
Status: current. Reviewed against: `900bf662` and this revision.

The `Homelab` vault holds one item per workload or operator credential. Use
the item name referenced by its consumers and use the concealed field named by the consumer. Most items use `value`; backup items use named credential and password fields. Optional notes belong on the same item. OpenTofu and the
[Tailscale router](../apps/platform-system/tailscale-router.md) use separate OAuth clients.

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

## Workstation sign-ins

[Hermes enrollment and recovery](../apps/workstations/hermes.md) use the
operator's SSH public key and interactive guest Tailscale enrollment.
Keep the private key on the operator's machine. The guest does not need
router OAuth credentials, cluster credentials or forwarded SSH agents.
Webapp access uses the operator's Nous Portal identity. Hermes and Codex
CLI each use a fresh ChatGPT sign-in under the unprivileged user. The
[initial settings](../../../ansible/roles/hermes_guest/files/hermes.yml)
disable automatic credential borrowing and model fallback chains.
The [owner can edit these settings](../apps/workstations/hermes.md#owner-settings-and-plugins).
Recheck them before signing in again after a provider change.
Both tools run as the same Linux user and can read that user's files.
Decline imports and keep API keys out of the guest.

Check [Webapp access](../apps/workstations/hermes.md#one-gateway-for-mac-and-phone)
and [model sessions](../apps/workstations/hermes.md#independent-model-sessions)
separately. Run the checks privately as `hermes` and repeat only the affected login.

| What failed | Check | Recovery |
| --- | --- | --- |
| Browser access | LAN or Tailscale connectivity and `hermes webapp --status` | Use the [private HTTPS origin](../apps/workstations/hermes.md#one-gateway-for-mac-and-phone) and the registering Nous account. |
| Hermes model login | `hermes auth list openai-codex` | Run `hermes auth add openai-codex` and decline imports. |
| Codex CLI login | `codex login status` | Run `codex login` or `codex login --device-auth`. |

If a plan limit is exhausted, wait for the reset. Keep the existing provider.
Exclude reusable credentials and browser data
from recovery archives. After a rebuild verify the SSH host key before
re-enrolling the guest and each client.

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
