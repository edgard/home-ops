# Secrets maintenance and recovery

Purpose: provision, rotate and recover credentials delivered through 1Password.
Status: current. Reviewed against: `5d790431` and this revision.

## Setup without cluster access

Install the native 1Password CLI v2 (`brew install --cask 1password-cli`) and the [operator tools](../agent-workflow.md#local-setup).
Use a human account with access to the `Homelab` vault and to the ESO token
item in its existing `Personal` vault. On a new machine, run `op account add`
once. Enter the sign-in address, account email, Secret Key and password at the
terminal prompts. [Manual CLI sign-in](https://developer.1password.com/docs/cli/sign-in-manually/)

Run these commands in the same shell you will use for Task. Set `OP_ACCOUNT`
to the configured account shorthand, address or ID if you use multiple accounts.

```sh
export OP_BIOMETRIC_UNLOCK_ENABLED=false
eval "$(op signin)"
task deps
task secrets:login
task secrets:check scope=cluster
task secrets:check scope=terraform
```

For multiple accounts use `eval "$(op signin --account "$OP_ACCOUNT")"`.
`task secrets:login` checks the current shell's session. Sign in again when it
expires. Keep passwords, session variables and service tokens out of shell
startup files, `.envrc`, commands saved to history, and Git.

## Operator commands and ordinary rotations

| Scope | Inputs and consumers |
| --- | --- |
| `talos` | `task talos:gen` reads the existing cluster identity. |
| `platform` | Foundation, claim preparation, handoff and token rotation read the ESO bootstrap token from `op://Personal/_home-ops-eso/token`. |
| `cluster` | `task cluster:create` needs the Talos identity and the bootstrap token. |
| `terraform` | `task tf:plan` and `task tf:apply` read the OpenTofu backend and provider inputs. |

The [scope files](../../../ansible/roles/cli_secrets/files) hold references only.
Application values use `op://Homelab/<item>/value`. Maintain each credential
on its owning item. The Tailscale OAuth client secret feeds two consumers.
The Cloudflare DNS and cert-manager credentials can rotate independently.

After changing a value, run `task secrets:refresh` with the cluster context and
check the affected application's login, request or backup operation. This task
uses existing Kubernetes access. It requests a fresh reconciliation of the direct
ExternalSecrets, checks their target keys, then refreshes the home-automation
Restic relay. Direct reads otherwise run on a six-hour interval. Updating
Grafana's persisted administrator account also requires the
[Grafana procedure](../apps/platform-system/grafana.md#credentials-and-access).

## Provision ESO access

Create a service account with `read_items` access to the `Homelab` vault alone.
Save its token in the concealed `token` field of `Personal/_home-ops-eso`.
The platform scope supplies this recovery copy to foundation bootstrap. Preflight
checks the vault grant and reads every required application field before it
changes the cluster. Verify the store reaches Ready and run `task secrets:refresh`
after restoring a cluster.

Check the service account's actual hourly and daily usage in 1Password when
adding consumers or changing refresh intervals. Allow headroom for forced
refreshes and retries. [1Password service account rate limits](https://developer.1password.com/docs/service-accounts/rate-limits/)

## Rotate the ESO service account token

In 1Password, rotate the ESO token with an overlap that keeps the previous
token valid through verification. Save the replacement in the same field of
`Personal/_home-ops-eso`. Verify and apply the replacement from the signed-in operator shell.

```sh
task secrets:check scope=platform
task secrets:sync-cluster-token
```

The sync task validates provider access before changing the cluster Secret and
renews the store's SDK client before checking fresh delivery. On a failed
replacement it attempts to restore the previous Kubernetes token, renews the
client and verifies delivery again. Check the reported outcome and restore the
prior token in the Personal item if the previous credential is back in use. Keep
the overlap until target and consumer checks pass. [1Password token rotation](https://developer.1password.com/docs/service-accounts/manage-service-accounts/)

## Recover an operator machine

Restore human 1Password access and the repository tools, sign in and check the
scopes above. Recover the nonsecret node, disk, context and path settings in
the ignored `.envrc`. `KUBECONFIG` selects one destination file.
`TALOSCONFIG`, `TALOS_CONTROLPLANE_CONFIG_PATH` and `TALOS_CONFIG_DIR` govern
the generated client and machine files. Regenerate restricted files with
`task talos:gen` using the cluster's existing identity. Verify client access
before applying configuration.

For a new control plane, follow the [Talos bootstrap](../architecture/talos-bootstrap.md).
Preflight checks the service account's access and authenticates Git against the
merged checkout before node mutation. Foundation brings up the 1Password store.
Handoff verifies the captured Git revision, generated children and fresh credentials
before accepting recovery.

Preserve protected OpenTofu state backups and historical B2 versions. For
recovery from a state containing retired Bitwarden data sources, follow the
[historical state migration](https://github.com/edgard/home-ops/blob/8a41b43d2b9ec1d0eaa815500132e42ef9b5abe1/docs/wiki/operations/secrets-maintenance.md)
and protect newer state from overwrite. Credential, state, plan, crash and
backup artifacts belong outside Git.

## Historical Secrets Manager recovery

Preserve the normal recovery window for records already in Secrets Manager
Trash. Keep the project and organization access required for restoration until
that window expires. Remove the empty project only after the window has closed.
The [migration inventory and retirement procedure](https://github.com/edgard/home-ops/blob/5d79043117397834ab2324f241d6af7d15b025c0/docs/wiki/operations/secrets-maintenance.md#stage-the-bitwarden-migration)
records the owner/admin inventory, including unassigned records, and how to
verify source IDs against the migrated items before retiring access.

## Sources

- [Task entry points](../../../Taskfile.yaml) and [CLI references](../../../ansible/roles/cli_secrets/files)
- [1Password store](../../../apps/platform-system/external-secrets/manifests/onepassword-store.clustersecretstore.yaml)
- [Bootstrap preflight](../../../ansible/roles/platform/tasks/preflight.yml) and [application access check](../../../ansible/roles/platform/tasks/application_access.yml)
- [Token replacement](../../../ansible/roles/platform/tasks/sync_token.yml) and [fresh reconciliation](../../../ansible/roles/platform/tasks/verify_secrets.yml)
- [ESO SDK provider](https://external-secrets.io/latest/provider/1password-sdk/) documents vault selection, token references and item field syntax.

## Related pages

- [Secrets and credentials](../architecture/secrets.md)
- [Talos bootstrap](../architecture/talos-bootstrap.md)
- [Terraform](../architecture/terraform.md)
- [Backup and recovery](../architecture/backup-recovery.md)
