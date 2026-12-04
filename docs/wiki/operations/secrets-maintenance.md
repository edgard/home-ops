# Secrets maintenance and recovery

Purpose: operate the 1Password delivery paths and verify the transition from Bitwarden.
Status: current. Reviewed against: `bcbbe16f` and this revision.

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

## Stage the Bitwarden migration

1. **Inventory the source.** Select the homelab organization in Bitwarden Secrets
   Manager as an owner or admin. Reconcile the UUIDs in the organization-wide
   Secrets list, including unassigned records, with the projects being copied.
   An owner/admin Secrets Manager export can also provide that inventory. The `home-ops` project
   has 44 known records. These comprise 29 workload inputs, six additional
   operator inputs, the former ESO token, and eight records with no current
   repository reference.
   A project token sees only its grants. Inspect Secrets Manager Trash separately
   and preserve the existing recovery window for records already in Trash.
   The scope is this organization's Secrets Manager data. Personal Password
   Manager items and other organizations are outside the migration.
   [Bitwarden export scope](https://bitwarden.com/help/export-secrets-data/)
2. **Copy and verify.** Create the `Homelab` vault. For each active source
   record, create one item with the original title, notes and an exact concealed
   `value` field. Keep a private mapping from source project and record ID to
   destination item ID, including unassigned records. Compare titles, notes and
   values byte-for-byte, including multiline and trailing characters. Reconcile
   counts and resolve duplicate titles or conflicting existing items before
   enabling consumers. Preserve records with equal values as distinct items.
   Handle plaintext exports in an owner-only temporary location outside the
   checkout and remove them after verification. Save only counts and pass/fail
   results in a PR.
3. **Provision the cluster identity.** Create an ESO service account with read
   access to Homelab only. Verify the grant in 1Password and save its token as
   the concealed `token` field of `Personal/_home-ops-eso`. The migrated
   `eso_bws_access_token` record holds the old provider's token. Keep the
   original machine account and token active for rollback. Bitwarden exports
   omit machine account and access-token configuration.
4. **Canary before switching.** Use the operator session to stage
   `platform-system/onepassword-credentials` with its `token` key over private
   input, then apply the new store manifest beside `external-secrets-store`.
   Confirm the service account can read the expected vault, the store is Ready,
   and temporary ExternalSecrets can read the proposed mappings into separate
   targets. Compare the canary data privately with the existing targets. Remove
   the canaries and their targets after verification. Argo switches the
   production credentials after the consumer change merges.
5. **Verify the cutover.** Before merge, check the `cluster` and `terraform` scopes and run
   `task tf:plan` for a zero-change result. After Argo syncs the merged revision,
   run `task secrets:refresh`. Compare the previous and current target data
   privately, including templated Argo credentials and the Restic relay. Check
   repository access, application health and the operations that consume the
   credentials. Inspect the ESO service account's actual hourly and daily usage
   in 1Password. Observe at least 24 hours of normal scheduled reads and confirm
   fresh Ready conditions, stable consumers and adequate headroom for refreshes
   and retries. [1Password service account rate limits](https://developer.1password.com/docs/service-accounts/rate-limits/)
6. **Retire the old provider separately.** After acceptance, remove the
   Bitwarden store, SDK server, TLS resources and old bootstrap Secret through
   the follow-up cleanup. Verify the new store, direct targets and relay again.
   Repeat the organization inventory immediately before retirement and verify every
   source ID against its destination. Revoke the homelab machine tokens and
   verify fresh authentication fails. Remove the dedicated machine account,
   migrated Secrets Manager records. Keep any project and organization access
   needed to recover prior Trash entries until their normal window expires.
   Remove the empty project when that window has passed. Archive the migrated copy of
   the revoked token. Remove its old Keychain entry, BWS session state and
   homelab-only CLI, then repeat the operator checks and cluster refresh.

For rollback during observation, revert the consumer cutover through GitOps.
Check the old store, SDK, TLS and token are ready, reconcile the original
ExternalSecrets, then verify every target and consumer. If a credential changed
after cutover, reconcile its current valid value with the rollback source before
switching that consumer. The [pre-cutover runbook](https://github.com/edgard/home-ops/blob/bcbbe16f31dad3a79f8213b711f990faa72e7d48/docs/wiki/operations/secrets-maintenance.md)
preserves the operator commands for the restored revision.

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
