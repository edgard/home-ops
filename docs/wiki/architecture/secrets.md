# Secrets and credentials

Purpose: explain 1Password value ownership, operator access and Kubernetes delivery.
Status: current. Reviewed against: `cbfacfaa` and this revision.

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
Keep the private key on the operator's machine. Keep router OAuth
credentials and SSH agent forwarding off the guest. Guest provisioning
requires no cluster credentials. [Cluster enrollment](#hermes-cluster-access)
is a separate operator step.

The [guest role](../../../ansible/roles/hermes_guest/tasks/main.yml) grants
`hermes` unrestricted passwordless sudo despite the locked login password.
Code running unconfined as `hermes` can change local safeguards, read guest
credentials and use any enrolled cluster access. Keep Codex sandbox
restrictions in place. Follow the [commissioning checks](../apps/workstations/hermes.md#provision-the-guest)
and [explicit removal procedure](../apps/workstations/hermes.md#withdraw-guest-administration).

Webapp access uses the operator's Nous Portal identity and a dashboard
client ID. The VM needs no Nous provider login, inference key or cloud
agent permission. Hermes and Codex CLI each use a fresh ChatGPT sign-in
as `hermes`. The
[initial settings](../../../ansible/roles/hermes_guest/files/hermes.yml)
disable automatic credential borrowing and model fallback chains.
The [owner can edit these settings](../apps/workstations/hermes.md#owner-settings-and-plugins).
Recheck them before signing in again after a provider change.
Both tools run as the same Linux user and can read that user's files.
Decline imports. The sole API key exception is optional
[Jev effort scoring](../apps/workstations/hermes.md#enroll-or-remove-jev).
Jev can receive current task text, including pasted secrets. It cannot
replace ChatGPT for answers. Only the operator transfers `TYPESAFE_API_KEY`
from 1Password over pinned SSH stdin to the private Hermes profile.
Keep it out of provisioning, Codex configuration, diagnostics and SSD
exports. Revoke on exposure and enroll separately after recovery.

After enrollment or recovery, check these boundaries privately.

- In [Nous Account Settings](https://portal.nousresearch.com/account-settings),
  enable Privacy Mode and leave [ChatGPT plan sharing](https://portal.nousresearch.com/help/chatgpt-plan-sharing)
  off under Linked Accounts. Using ChatGPT to sign in does not require
  sharing. In [ChatGPT Usage](https://chatgpt.com/#settings/Usage), keep
  plan access disabled for Hermes Portal.
- In [Connected Agents](https://portal.nousresearch.com/docs/account-and-sessions),
  expect dashboard and mobile sessions. Revoke any terminal session
  belonging to this VM. Keep the Webapp registration.
- On a retained profile, check `nous.guest` and use
  `hermes config set nous.guest false` if needed. Verify the profile and
  [shared store](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/hermes_cli/auth_nous.py#L463-L482)
  without printing tokens. Stop and investigate any failure.

```sh
python3 - <<'PY'
import json
from pathlib import Path

home = Path.home() / ".hermes"
auth = json.loads((home / "auth.json").read_text())
if any("nous" in auth.get(key, {}) for key in ("providers", "credential_pool")):
    raise SystemExit("Unexpected Nous provider on the VM")
if (home / "shared/nous_auth.json").exists():
    raise SystemExit("Unexpected shared Nous credential on the VM")
PY
```

Check [Webapp access](../apps/workstations/hermes.md#one-gateway-for-mac-and-phone)
and [model sessions](../apps/workstations/hermes.md#independent-model-sessions)
separately. Run the checks privately as `hermes` and repeat only the affected login.

| What failed | Check | Recovery |
| --- | --- | --- |
| Browser access | LAN or Tailscale connectivity and `hermes webapp --status` | Check the [Webapp client ID and redirect URI](../apps/workstations/hermes.md#one-gateway-for-mac-and-phone) under the registering Nous account. |
| Hermes model login | `hermes auth list openai-codex` | Run `hermes auth add openai-codex` and decline imports. |
| Codex CLI login | `codex login status` | Run `codex login` or `codex login --device-auth`. |

If a plan limit is exhausted, wait for the reset. Keep the existing provider.
Exclude reusable credentials and browser data
from recovery archives. After a rebuild verify the SSH host key before
re-enrolling the guest and each client.

## Hermes cluster access

[Enrollment and renewal](../apps/workstations/hermes.md#cluster-operations)
use a fresh key and a `kubernetes.io/kube-apiserver-client` CSR with
`CN=hermes-workstation` and no organization groups. The [signer](https://kubernetes.io/docs/reference/access-authn-authz/certificate-signing-requests/)
controls lifetime. Never copy the Mac admin kubeconfig or issue a
ServiceAccount token. Exclude `~/.kube` and key material from Git, logs,
chat and [SSD exports](../apps/backup-system/backup-checks.md#hermes-ssd-export).

Treat every process running as `hermes`, including plugins and builds, as
a potential cluster administrator. Mode `0600` cannot isolate same-user code.
The [grant](../../../apps/workstations/hermes/manifests/hermes.clusterrolebinding.yaml)
allows reading Secrets including the ESO token, changing workloads and
creating other grants. A compromise can expose the whole Homelab vault.
Keep [scoped tasks](../../../ansible/roles/cli_secrets/files/scoped.py)
requiring a signed-in `op` session or `admin@homelab` on the Mac.
Do not import those credentials to satisfy task prerequisites.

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
