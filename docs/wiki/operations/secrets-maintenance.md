# Secrets maintenance and recovery

Purpose: provision, rotate and recover credentials delivered through 1Password.
Status: current. Reviewed against: `beba907a` and this revision.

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
| `talos` | `task talos:gen` and `task cluster:create` read the existing Talos identity. |
| `platform` | Foundation, claim preparation, handoff and token rotation read the ESO bootstrap token from `op://Personal/_home-ops-eso/token`. |
| `cluster` | `task secrets:check scope=cluster` verifies that the Talos identity and the ESO bootstrap token both resolve. |
| `terraform` | `task tf:plan` and `task tf:apply` read the OpenTofu backend and provider inputs. |

The [scope files](../../../ansible/roles/cli_secrets/files) hold references only.
In `Homelab`, store credentials in the fields named by their consumers. Most items use a concealed `value` field. The multi-field backup items are described below. The [router](../apps/platform-system/tailscale-router.md#operational-note) has a dedicated Tailscale OAuth client. Keep OpenTofu’s client ID and secret separate. OpenTofu and cert-manager use separate Cloudflare credentials.

Use the deployed Git revision and the intended `KUBECONFIG` and `KUBE_CONTEXT`
for secret refresh and token rotation. Both commands take the ExternalSecret
mappings from local committed `HEAD` and operate on the selected Kubernetes
context. After changing a workload credential, run `task secrets:refresh`.
It requests fresh reconciliation and checks populated target keys using existing
Kubernetes access. Then verify the affected application's login, request or
backup operation. Direct reads otherwise run on a six-hour interval. Updating
Grafana's persisted administrator account also requires the
[Grafana procedure](../apps/platform-system/grafana.md#credentials-and-access).
For OpenTofu credentials, run `task tf:plan` to verify backend and provider access.

## Hindsight

The operator owns two independent high-entropy concealed fields in Homelab.
[API delivery](../../../apps/selfhosted/hindsight/manifests/hindsight-credentials.externalsecret.yaml)
at wave -1 supplies only `hindsight_api_token/value` (a single bearer token
without whitespace). Leave Karakeep and its provider key unchanged. Even an
empty inherited metered key blocks Hindsight startup.
[Database delivery](../../../apps/selfhosted/hindsight/manifests/hindsight-db-credentials.externalsecret.yaml)
uses `hindsight_db_password/value` for the application role. Use only ASCII
letters, digits and `-._~` because the chart inserts it into a URL verbatim.
Verify read access without printing values. Never distribute the provider or
database credential to Hermes.

Drain writes and stop the API and embedded worker before rotation. For a DB
change use local socket administration in the database pod and interactive
psql `\password hindsight` to align the stored role with the new field.
Bootstrap SQL runs only on empty storage. Refresh ESO and verify fresh keys.
Restart the DB pod after a password change so its login probe picks up the
new value. Recreate the API for any change because it reads the environment
at startup. Verify [authenticated operations](../apps/selfhosted/hindsight.md#access-and-verification)
and rejection of retired tokens before resuming.
If verification fails, keep writes fenced and reconcile the role, vault and
consumers to a known good set. Never reactivate compromised credentials.

### Hindsight plan login

Use a private operator terminal without recording. Never copy workstation,
Hermes or Codex credentials. Stage the [protected PVC](../../../apps/selfhosted/hindsight/manifests/hindsight-chatgpt.persistentvolumeclaim.yaml)
before provider rollout. For renewal after loss, revocation or failed refresh,
follow the [failed replacement fence](../apps/selfhosted/hindsight.md#failed-replacement)
first. Revoke compromised access at the provider. Retain the PVC. Confirm no
other pod consumes it throughout login, even on the same node with RWO.

Create a temporary `hindsight-login` Job in `selfhosted` outside GitOps with
the verified digest of the [pinned API](../../../apps/selfhosted/hindsight/app.yaml)
image running only `sleep 900`. Set deadline 900s, TTL 60s, no retries,
restart Never, no service account token, service links or application secrets.
Use non-root UID/GID and fsGroup 1000, OnRootMismatch, RuntimeDefault seccomp,
drop all capabilities and disable privilege escalation. Mount only the bound
`hindsight-chatgpt` claim at `/home/hindsight/.hindsight` and set
`HINDSIGHT_API_LLM_CHATGPT_HOME=/home/hindsight/.hindsight/chatgpt`.

```sh
kubectl -n selfhosted exec -it job/hindsight-login -- hindsight-admin chatgpt login --no-browser --enable-plan-usage
```

Before opening the private sign-in link, set `PORT` to the loopback callback
port from the login flow in a second local terminal and run

```sh
kubectl -n selfhosted port-forward --address 127.0.0.1 job/hindsight-login "$PORT:$PORT"
```

Complete consent locally. Stop forwarding and verify ownership and modes
without reading values (0700 directory, 0600 credentials.json and host_id).
On success or failure delete the Job with foreground cascading deletion and
confirm pod exit and exclusive access before retry or API startup. Repeat
with a fresh helper as needed. The [startup guard](../../../apps/selfhosted/hindsight/values.yaml)
checks private state and durable native refresh on remount. Hold on failure.

## Forgejo server enrollment

Only provision a confirmed new installation. For existing data or a missing
key, keep the server and runner held and recover the original item versions.
Keep the owner's login in the personal vault. Sign in as above, check the
account and run the [helper](../../../apps/selfhosted/forgejo/operator/enroll.py)
from one operator terminal with OpenSSL available.

```sh
.venv/bin/python apps/selfhosted/forgejo/operator/enroll.py provision
```

This creates only missing [server items](../../../apps/selfhosted/forgejo/manifests/forgejo-credentials.externalsecret.yaml)
in `Homelab`. Each is a Password tagged `workload`. Its required password
and concealed `value` field receive the same generated value through
[1Password CLI stdin](https://developer.1password.com/docs/cli/item-create/).
ESO reads `value`. The helper checks the resulting values without printing
them and refuses ambiguous, archived or malformed items. Resolve conflicts
privately. Never regenerate keys to repair a failed start.

Follow the [Forgejo procedure](../apps/selfhosted/forgejo.md) to verify the
held revision, no writers, fresh claim binding and delivered credentials.
Create only the idle enrollment pod. Save `POD_UID` from the create response,
not a later lookup by name. Set `CLAIM_UID` to that independently
checked PVC UID and `EVIDENCE` to an absolute, unused file path in a private,
backed-up directory outside Git and the cluster. Suspend credential edits
until enrollment finishes.

```sh
.venv/bin/python apps/selfhosted/forgejo/operator/enroll.py enroll \
  --claim-uid "$CLAIM_UID" --pod-uid "${POD_UID:?}" --evidence "$EVIDENCE"
```

The helper compares all six mounted inputs and the Kubernetes Secret with
1Password before initializing the empty claim. It independently checks the
installation and key digests, SSH public fingerprint, server version and
item IDs and versions before saving the private identity record with mode
`0600`. Preserve it and the matching 1Password versions for every retained
backup, including offsite copies. Before retiring a key, preserve its
recoverable version independently of 1Password history expiration. Plan any
rotation with the corresponding data migration and verify decryption on a
disposable restore. A secret refresh alone cannot rotate these keys.

On any failure keep access and polling withdrawn. An interrupted enrollment
can leave partial data and an empty evidence file. Inspect privately and
preserve both. Never re-enroll or adopt an existing claim. Resolve identity
mismatches against independent evidence before proceeding.

## Forgejo mail

Confirm iCloud Mail, two-factor authentication and permission to send from
the created custom-domain address. DNS records alone cannot prove authorization.
In `Homelab/forgejo_mail` save three concealed, single-line fields together.
Use the full iCloud login address for `login`, the authorized bare address for
`from` and a dedicated Apple app-specific password for `password`. Never use
the account password. Keep these out of enrollment and recovery evidence.

The [mail mapping](../../../apps/selfhosted/forgejo/manifests/forgejo-mail-credentials.externalsecret.yaml)
is in `manifests/`. Provision the item before syncing this revision.
For new installations and recovery, keep mail and its mount off until delivery
is verified. The [platform inventory](../../../ansible/roles/platform/tasks/secret_inventory.yml)
then includes these fields in [access checks](../../../ansible/roles/platform/tasks/application_access.yml),
refresh and handoff even if the pod can run without them. Before cold recovery
with unavailable fields, return the mapping to `stages/` through Git. Preserve
all platform checks.

Confirm Argo applied that revision. From the same committed revision run
`task secrets:refresh` and require fresh Ready status and three populated
keys in `selfhosted/forgejo-mail-credentials` without printing values.
Then follow [mail activation and delivery checks](../apps/selfhosted/forgejo.md#outbound-mail).

For rotation, overlap passwords, update the item, refresh and verify again.
Reloader watches only the bootstrap and mode ConfigMaps and server Secret.
Mail replacement or deletion leaves the running process using its old copy.
Change a nonsecret pod-template annotation by reviewed PR to restart, repeat
delivery checks and verify unchanged identity before revoking the old password
at Apple. For immediate withdrawal revoke at Apple first. For planned retirement
roll back both switches, return the mapping to `stages/` by PR, confirm pruning,
then revoke and retire the item.

## Restored Forgejo access

Keep access and egress fenced and runners stopped. A restored database can
revive previously removed identities. Compare owners, administrators,
accounts, teams and repository grants, sessions, tokens, SSH and deploy
keys, OAuth applications, integrations and runner registrations with an
independent record of intended access and revocations. Invalidate stale
sessions and revoke or rotate anything superseded or uncertain. Prove denial
with controlled obsolete credentials and verify the intended owner still
has access. Record only outcomes, never the values.

Review webhook URLs, secrets, queued deliveries, pending jobs and mail.
Cancel obsolete work before releasing the fence. If the records cannot
be reconciled, stay isolated. Follow [the release order](velero-recovery.md#resume-forgejo)
including re-registration after data replacement. Keep mail a separate
activation and test the single intended runner last.

## Forgejo runner credentials

Keep the intended owner scope, commissioning status and managed registration
UUID history outside the server database. Keep tokens out of that record.

For first enrollment only, verify the intended account owns the approved
repositories and no eligible registration exists. Keep the runner held
without its ExternalSecret. From the worktree root with 1Password unlocked
run the [registration helper](../../../apps/selfhosted/forgejo/operator/enroll_runner.py)
once, with the original server `identity` beside the new record.

```sh
.venv/bin/python -B apps/selfhosted/forgejo/operator/enroll_runner.py \
  --owner edgard --evidence "$HOME/.local/share/home-ops/forgejo/runner.json"
```

The helper checks the server identity, creates one persistent owner runner
via [offline registration](https://forgejo.org/docs/latest/admin/actions/registration/#offline-registration)
with the token on stdin and verifies both concealed vault fields. The private
record contains the UUID and a token digest. Preserve it even on failure.
If interrupted, keep polling held, reconcile the record, registration and
items privately and revoke incomplete registrations before trying again.
Record commissioning only after the first successful job.

For replacement or recovery hold polling and client routes. Review every
eligible registration over the loopback connection, stop on unknown entries
and revoke superseded registrations. For a commissioned runner create one
fresh owner registration. Save the UUID and token from that registration in
separate `Homelab` Password items `forgejo_runner_uuid` and `forgejo_runner_token`
tagged `workload` with a concealed `value` field. Follow the
[runner procedure](../apps/selfhosted/forgejo-runner.md) to refresh delivery.
Verify the delivered UUID and token together against the independent record.
A Ready ExternalSecret alone can still deliver a mixed pair during rotation.
Use a non-polling registration check over loopback and require the current
pair to succeed. Confirm revoked identities fail
before reopening routes. Inspect queued jobs before resuming polling last.
For a retired or never commissioned runner, verify no eligible registration
remains and keep it held.

## Backup credentials

For [Hermes capture](../apps/backup-system/backup-checks.md#hermes-ssd-export),
enroll a separate `backup_hermes_transfer` item with its own Ed25519
`id_ed25519` and pinned `known_hosts` entries. Rotate the matching guest
public key and recheck read-only SFTP before resuming the job. Keep
repository keys off the guest and verify a changed SSH fingerprint by console.

Keep the gateway administrator, Velero and workstation S3 identities in separate Homelab items. Preserve both Kopia repository passwords independently of the cluster. `backup_b2` holds the single bucket-scoped key used by the nightly rclone mirror and offsite recovery. See the [backup store](../apps/backup-system/backup-store.md) and [workstation enrollment](../apps/backup-system/backup-checks.md) for field mappings and source registration.

## Provision ESO access

Create a service account with `read_items` access to the `Homelab` vault alone.
Save its token in the concealed `token` field of `Personal/_home-ops-eso`.
The platform scope supplies this recovery copy to foundation bootstrap. Foundation and token rotation verify the vault grant and require a nonempty value for every committed workload field with the service account. Claim preparation and handoff read the Argo CD Git credential fields to authenticate the canonical repository and verify the merged revision. Handoff then checks fresh delivery through ESO after workload release. Verify the store reaches Ready and run `task secrets:refresh`
after restoring a cluster.

Check the service account's actual hourly and daily usage in 1Password when
adding consumers or changing refresh intervals. Allow headroom for forced
refreshes and retries. [1Password service account rate limits](https://developer.1password.com/docs/service-accounts/rate-limits/)

## Rotate the ESO service account token

Use the authenticated Talos client and set `TALOS_NODE`, `TALOS_INSTALL_DISK`,
`TALOS_INSTALL_SERIAL` and `TALOS_UPLINK_MAC` from the hardware record.
The [target check](../../../ansible/roles/platform/tasks/target.yml) verifies
the physical node and matches its UUID and address to the selected Kubernetes
context before the replacement. Resolve any mismatch before retrying.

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
Cluster creation requires workstation SSH access to the canonical GitHub repository
and an enrolled GitHub host key. It checks the clean tracked checkout against
remote `master` before resolving the Talos identity. The verified revision
reaches Ansible without forwarding the SSH agent. After pool release, foundation
checks the service account's access, authenticates the GitOps credentials and
brings up the 1Password store.
Handoff verifies the captured Git revision, generated children and fresh credentials
before accepting recovery.

## Sources

- [Task entry points](../../../Taskfile.yaml) and [CLI references](../../../ansible/roles/cli_secrets/files)
- [1Password store](../../../apps/platform-system/external-secrets/manifests/onepassword-store.clustersecretstore.yaml)
- [Foundation preflight](../../../ansible/roles/platform/tasks/bootstrap.yml) and [application access check](../../../ansible/roles/platform/tasks/application_access.yml)
- [Committed source export](../../../ansible/roles/platform/tasks/with_sources.yml) and [workload refresh](../../../ansible/roles/platform/tasks/refresh_secrets.yml)
- [Token replacement](../../../ansible/roles/platform/tasks/sync_token.yml) and [fresh reconciliation](../../../ansible/roles/platform/tasks/verify_secrets.yml)
- [ESO SDK provider](https://external-secrets.io/latest/provider/1password-sdk/) documents vault selection, token references and item field syntax.

## Related pages

- [Secrets and credentials](../architecture/secrets.md)
- [Talos bootstrap](../architecture/talos-bootstrap.md)
- [Terraform](../architecture/terraform.md)
- [Backup and recovery](../architecture/backup-recovery.md)
