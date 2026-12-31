# Hermes workstation

Purpose: operate the persistent Debian workstation shared by Hermes and its operator.
Status: current. Reviewed against: `8f9ff2dc` and this revision.

Open [Hermes](https://hermes.edgard.org) on the home network or through
Tailscale when away. Sign in with the Nous Portal account that registered
the workstation. Keep the guest's own MagicDNS name for SSH.

The gateway, browser profile, desktop tools and documents live on the SSD.
Keep repositories and worktrees on the separate projects disk. Push changes
worth keeping after review. Project files have no backup. Keep Dot available
until the private, disconnected and recovery checks pass.

## Automatic startup

The [VM](../../../../apps/workstations/hermes/values.yaml) uses `Always`.
KubeVirt brings it back after guest poweroff or node restart. Each new
launcher must pass the [disk checks](../../operations/hermes-launch.md).
For a persistent stop, disk work or cold handoff, set `Halted` in Git.
Use `Manual` for controlled starts during first enrollment or recovery.
The [daily SSD capture](../backup-system/backup-checks.md#hermes-ssd-export)
needs a fresh export after each boot. Suspend it before a planned stop.

## Prepare the operator Mac

Follow the [tool setup](../../agent-workflow.md#local-setup). Install
`virtctl` for the Mac's architecture from the [KubeVirt release](https://github.com/kubevirt/kubevirt/releases)
matching the operator. Check the asset SHA-256 against its release digest
and compare client and server with `virtctl version`. Select the verified
`admin@homelab` context before using the commands below.

Apply the home [chezmoi SSH template](https://github.com/edgard/dotfiles/blob/5f2827deaf8522e4c6273582ab16caf4497dbb6d/home/dot_ssh/config.tmpl)
with `chezmoi apply ~/.ssh/config`. Restore the operator's SSH private key
separately. Check `ssh -G hermes` for the expected key and local port.
Both aliases use `hermes-workstation` in `~/.ssh/known_hosts`.

[Sign in to 1Password](../../operations/secrets-maintenance.md#setup-without-cluster-access)
and use the Homelab Password item `hermes_recovery`. Its password field
holds the storage inventory as JSON, `ssh_host_key` holds the verified
public key line and `drills` preserves older recovery evidence. Keep
private keys and account sessions out of this item. New [capture proofs](../backup-system/backup-checks.md#confirm-the-offsite-generation)
travel with the workstation mirror. Save the original Job proof, approved
mirror enrollment and matching release independently for each drill.

For retained disks, read the expected identities in a private shell
before comparing them with the disks and bindings on the target.

```sh
inventory=$(op read op://Homelab/hermes_recovery/password)
DATASET=$(printf '%s' "$inventory" | jq -er .datasetGUID)
ROOT_UUID=$(printf '%s' "$inventory" | jq -er .rootUUID)
PROJECTS_UUID=$(printf '%s' "$inventory" | jq -er .projectsUUID)
```

## Admit the disks

Start with the [VM](../../../../apps/workstations/hermes/values.yaml) at
`Halted` on the merged revision. Check the [operator](../kubevirt/kubevirt.md)
and [launcher gate](../../operations/hermes-launch.md) first. Both claims
wait for explicit local volumes. Argo reconciliation cannot seed them.
Check the node's free CPU, memory, pod slots and both Tuppr targets.
Allow 16 GiB guest RAM plus actual launcher overhead and eight shared vCPUs.

[Hold workstation writers](../../architecture/storage.md#hold-workstation-writers)
through layout, staging and bind. Withdraw overlapping templates too; a
read-only parent can still expose writable submounts. Rehearse the hold and
rollback with the storage driver before production. Stop if it cannot be
made safe without interrupting unrelated work.

Use the [enrolled Talos inputs](../../architecture/talos-bootstrap.md#identify-the-node).
The [storage playbook](../../../../ansible/playbooks/hermes-storage.yml)
holds the platform lock and checks for stopped guests. On first installation
run the following command once. It previews and applies only the new Talos
directory, then creates the separate ZFS dataset. Keep its GUID off the node.

```sh
.venv/bin/ansible-playbook ansible/playbooks/hermes-storage.yml \
  -e hermes_operation=layout -e hermes_dataset=new
```

Verify the host and kubelet mounts. For an existing dataset set
`DATASET` to its recorded GUID and use that value in place of `new`.
Use an empty location for a new disk. For retained media substitute the
original GPT disk UUID or projects ext4 UUID independently. For a rehearsal
use the separate `hermes-smoke` namespace, smoke PV names and smoke directories
as described in the [disposable rehearsal](../../operations/hermes-launch.md#rehearse-on-disposable-disks).
Remove those fixtures before production.

```sh
.venv/bin/ansible-playbook ansible/playbooks/hermes-storage.yml \
  -e hermes_operation=prepare -e "hermes_dataset=$DATASET" \
  -e hermes_namespace=workstations -e hermes_root=new -e hermes_projects=new
```

The [disk helper](../../../../ansible/roles/platform/files/hermes-disk.sh)
verifies a dated [Debian cloud image](https://cloud.debian.org/images/cloud/trixie/20261217-2695/)
against the pinned SHA-512 before converting it. Debian publishes the checksum
over HTTPS without a detached signature. Preserve the SSD's 30% reserve,
including unallocated image space, active ephemeral requests and 8 GiB
scratch. The projects budget includes thin appdata claims and 8 GiB spare.
Record both resulting identifiers privately off the node. Set `ROOT_UUID`,
`PROJECTS_UUID` and the absolute path `PUBLIC_KEY_FILE` for the operator's
SSH public key. Binding verifies the images again read-only.

```sh
.venv/bin/ansible-playbook ansible/playbooks/hermes-storage.yml \
  -e hermes_operation=bind -e "hermes_dataset=$DATASET" \
  -e hermes_namespace=workstations -e "hermes_root=$ROOT_UUID" \
  -e "hermes_projects=$PROJECTS_UUID" -e "hermes_guest_public_key_file=$PUBLIC_KEY_FILE"
kubectl -n workstations get vm,pvc
```

For a retained system including after projects loss, **before bind** complete
[offline quarantine](../../architecture/storage.md#quarantine-a-retained-system)
and append `-e hermes_rescue=true` to the bind command. Normal bind checks
for the pristine Debian conversion. The [publication steps](../../../../ansible/roles/platform/tasks/hermes_publish.yml)
recheck the lock, writers, mounts and bindings after staging, before the
no-replace publication of each disk and during binding. Never rename a
`disk.partial` yourself.

On production bind the [storage role](../../../../ansible/roles/platform/tasks/hermes_disks.yml)
prints the path of a temporary private JSON file after both claims bind.
Compare the dataset GUID, disk UUIDs and PV and claim UIDs with the
expected inventory and any deliberate replacements. Save the verified
JSON in the item's password field. Keep the prior identities when
replacing storage. Confirm the saved value matches before removing
the temporary file. The playbook has no vault write access.

```sh
op read op://Homelab/hermes_recovery/password | jq -e --slurpfile expected "${RECORD:?Set the printed path}" '. == $expected[0]'
```

If interrupted, keep the VM stopped and follow
[interrupted disk preparation](../../architecture/storage.md#recover-interrupted-disk-preparation).
A PV request may already have succeeded. Resume by recorded UUID only for
a fully published disk. A private partial cannot be adopted.
The [binding command](../../../../ansible/roles/platform/files/hermes.py)
only creates missing objects. A replacement needs the new verified identity
map while Halted. For a retained OS follow the isolation steps in
[cold recovery](../../operations/velero-recovery.md#keep-workstation-storage-separate).

## Provision the guest

For a rebuild, remove the `lan` interface and network in Git while
`Halted`. Provision on the default masquerade pair alone. Retained systems
still require [disconnected rescue](../../operations/velero-recovery.md#rescue-a-retained-hermes-os)
before any networked boot. Complete recovery before [adding LAN SSH](#stage-lan-ssh).

Only after both bindings and the disposable failure cases pass, change
`runStrategy` to `Manual` through a PR. Wait for sync. Start once with
`virtctl -n workstations start hermes`. Attach `virtctl -n workstations console hermes`
to verify the ED25519 host fingerprint printed by cloud-init. Forward SSH
with `kubectl -n workstations port-forward service/hermes 2222:22`.
Keep that forward open in a separate terminal.

If the console is already at the login prompt, read the fingerprint from
the current launcher's serial log. Require an exact match before accepting
the key. The login banner alone cannot establish trust.

```sh
kubectl -n workstations logs -l kubevirt.io=virt-launcher -c guest-console-log --tail=-1 \
  | grep 'SHA256:.*(ED25519)'
candidate=$(ssh-keyscan -p 2222 -t ed25519 127.0.0.1 2>/dev/null | \
  awk '$2 == "ssh-ed25519" {print "hermes-workstation", $2, $3}')
printf '%s\n' "$candidate" | ssh-keygen -lf -
```

On first boot or a deliberate OS replacement, verify the fingerprint at
the console and update `ssh_host_key` with that exact public key line.
Also [repin SFTP](../backup-system/backup-checks.md#hermes-ssd-export)
before resuming capture. For retained systems require the existing
vault pin to match. Investigate any unexpected change.

On a new Mac, check for an existing entry with
`ssh-keygen -F hermes-workstation`. Only if absent, add the verified key.

```sh
pin=$(op read op://Homelab/hermes_recovery/ssh_host_key) &&
  test -n "$candidate" && test "$candidate" = "$pin" &&
  printf '%s\n' "$pin" >> ~/.ssh/known_hosts
```

Keep independent administrator access as `debian`. Before the first full
run, inspect and preserve any existing unmanaged `/etc/sudoers.d/hermes`.
The [guest role](../../../../ansible/roles/hermes_guest/tasks/main.yml)
grants `hermes` unrestricted passwordless sudo on this VM. Review plugins,
scheduled jobs, gateway commands and checkout scripts as potential guest
root code before running them. The `hermes_projects` tag skips the grant.

Keep the projects filesystem UUID from disk
admission and set `PUBLIC_KEY_FILE` to an absolute path to the operator's
OpenSSH `.pub` file. Run from the repository root after `task deps`.

KubeVirt can report Running while the guest is stuck in initramfs.
Check the console for a missing `PARTUUID` if SSH never comes up. Debian
uses the partition GUID to find root. Preserve it when resizing the image
and randomize only the [disk GUID](https://manpages.debian.org/trixie/gdisk/sgdisk.8.en.html).

```sh
ssh debian@hermes 'cloud-init status --wait && lsblk -o NAME,SERIAL,FSTYPE,UUID,SIZE,MOUNTPOINTS'
ANSIBLE_INVENTORY_ENABLED=host_list .venv/bin/ansible-playbook \
  -i hermes, -u debian ansible/playbooks/hermes-guest.yml \
  -e "hermes_guest_projects_uuid=$PROJECTS_UUID" \
  -e "hermes_guest_public_key_file=$PUBLIC_KEY_FILE"
```

The [role](../../../../ansible/roles/hermes_guest/tasks/main.yml) checks the disk
serials, ext4 identity and any current mount before installing packages. It
never formats a disk. An unmounted `/srv/projects` must stay root-owned and
unwritable to `hermes`. Check `hermes-check-projects` before work. If it fails,
stop project activity and inspect `findmnt -M /srv/projects`, `lsblk -f` and
`systemctl status srv-projects.mount` as the administrator. Resolve the disk
identity before rerunning provisioning. During the disposable pilot test an
absent and a wrong UUID. Verify SSH still works, the user gateway skips
startup, and no checkout appears on the SSD. Restore the admitted UUID.

As administrator, verify `systemctl is-active qemu-guest-agent tailscaled`,
`visudo -c` and locked status (`L`) from `passwd -S hermes`. Confirm key-only
SSH and denied root login. Check that `/etc/sudoers.d/hermes` is owned by
`root:root`, mode `0440`, contains only `hermes ALL=(ALL:ALL) NOPASSWD: ALL`
and stays unchanged on a second run.

In both a fresh SSH session and the gateway terminal as `hermes`, check
`id` for a nonzero UID and no privileged groups including `sudo` and
`docker`. Require `sudo -n -k id -u` to print `0` and `sudo -n -k -l` to
show passwordless access to all commands as any user and group. For daily
work use Docker without sudo. Check for absent `/run/docker.sock`, rootless
`docker info` and working `docker compose version` in both sessions.
The [rootless Docker user service](https://docs.docker.com/engine/security/rootless/)
uses the lingering user manager. Verify it returns after reboot before
any interactive guest login.

### Withdraw guest administration

Stop applying the grant. Reverting the role leaves the file in place.
As `debian` with sudo, remove `/etc/sudoers.d/hermes` or restore the saved
policy and run `visudo -c`. As `hermes`, run `sudo -k` and confirm
`sudo -n true` fails. Recheck independent administrator access and rootless
Docker. Removal leaves existing root processes and any persistence intact.
If compromise is suspected, follow the [recovery guidance](../backup-system/backup-checks.md#hermes-ssd-export).

## Cluster operations

Enrolled Hermes gets **cluster-admin by default**. The [GitOps binding](../../../../apps/workstations/hermes/manifests/hermes.clusterrolebinding.yaml)
grants that role only to User `hermes-workstation`. No pod or ServiceAccount
receives it. Review the [trust implications](../../architecture/secrets.md#hermes-cluster-access)
before enrollment. Keep repository changes on the PR path.

The [workstations project](../../../../argocd/projects/workstations.appproject.yaml)
allows ClusterRoleBinding resources by kind, not by subject. Treat changes to
this project and its applications as privileged. Confirm the parent synced
the project before checking the binding in the Hermes application.

The [guest role](../../../../ansible/roles/hermes_guest/tasks/user.yml) installs
`kubectl` without credentials. After merge and Argo sync, on the operator Mac,
verify `kubectl config current-context` returns `admin@homelab`, check
`openssl` is available and confirm [pinned SSH access](#provision-the-guest)
with `ssh hermes`. From the repository root run the
[enrollment helper](../../../../apps/workstations/hermes/operator/enroll_cluster.py).

```sh
python3 apps/workstations/hermes/operator/enroll_cluster.py
```

The helper requests a fresh 90-day client certificate. Record the issuer's
actual expiry. Only the dedicated kubeconfig with embedded CA, key and
certificate crosses SSH stdin. Leave unrelated configs intact and resolve
conflicts manually. Check the installed file and API access as `hermes`.

```sh
stat -c '%U %a' ~/.kube/config
kubectl config current-context
getent hosts kubernetes.default.svc.cluster.local
kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}{"\n"}'
kubectl auth whoami
kubectl auth can-i '*' '*' --all-namespaces
```

Expect `hermes 600`, context `hermes@homelab`, successful DNS resolution,
`https://kubernetes.default.svc.cluster.local:443`, username `hermes-workstation` and
`yes`. Investigate DNS or TLS failures without disabling verification.
Repeat the same Mac command before expiry and after a fresh SSD restore.
Renewal accepts only the helper's exact single-context JSON, endpoint,
references, CA, subject and matching key. An expired certificate from that
issuer is renewable. The helper locks the directory and rechecks the
original and candidate after authentication. Stop on changed files, links,
custom fields or CA rotation. Preserve and inspect the old file privately;
never force replacement or print embedded credentials.

For retirement or compromise, remove `hermes-workstation-admin` in Git.
After sync verify the binding is gone and the permission check returns
`no` with a still-valid certificate. Investigate any remaining grants.
**Renewal leaves old certificates valid.** Rebinding the username restores
access to every unexpired copy. After suspected theft, investigate persistence
and wait for exposed certificates to expire before regranting that name.

## Stage LAN SSH

Use an independent administrator machine for the restart. Keep the
[VM](../../../../apps/workstations/hermes/values.yaml) on masquerade alone
until guest protection is installed. Reserve `192.168.1.243` for
`02:42:c0:a8:01:f3` in UniFi, exclude DHCP conflicts and check leases,
static users, neighbors and DNS ownership. Stop on uncertainty. Check
the saved guest pin over both forwarded and owner tailnet SSH, independent
cluster access, disk identities and a recent verified backup.

On an existing SSD keep the original cloud-init and guest accounts. Open
`kubectl -n workstations port-forward service/hermes 2222:22` and verify
the [pinned alias](#provision-the-guest). Run only the [LAN tasks](../../../../ansible/roles/hermes_guest/tasks/lan.yml).
They install nftables without running the Debian upgrade or user setup.
Check any existing distribution firewall with the operator before proceeding.
Fresh full provisioning already includes these tasks.

```sh
ANSIBLE_INVENTORY_ENABLED=host_list .venv/bin/ansible-playbook \
  -i hermes, -u debian ansible/playbooks/hermes-guest.yml --tags hermes_lan
ssh debian@hermes 'systemctl is-enabled hermes-lan.service &&
  systemctl is-active hermes-lan.service &&
  sudo /usr/sbin/nft --check -f /etc/hermes-lan.nft &&
  sudo /usr/sbin/nft list table inet hermes_lan &&
  readlink /run/systemd/network/05-hermes-lan.network'
```

Compare both chains with the [rules](../../../../ansible/roles/hermes_guest/files/hermes-lan.nft).
The [boot unit](../../../../ansible/roles/hermes_guest/files/hermes-lan.service)
loads only this table before networkd and publishes the
[static profile](../../../../ansible/roles/hermes_guest/files/hermes-lan.network)
under `/run` on success. It requires both the MAC and the
[udev name](../../../../ansible/roles/hermes_guest/files/05-hermes-lan.link).
On a failed load or rename the [fallback](../../../../ansible/roles/hermes_guest/files/06-hermes-lan.network)
keeps the NIC down. Networkd can still start without the unit succeeding
or the NIC appearing. Never flush the ruleset or start the stock nftables
unit. Preserve Tailscale's chains. On disposable media verify primary SSH
with no LAN NIC and with a failed filter load and the LAN NIC down.

Drain work and take a verified backup. Keep capture clear of the restart.
Merge the protected VM template, [L2 attachment](../kube-system/multus.md#networking-and-monitoring)
using `br0` and private DNS together. Verify the live NAD, synced template,
claims, identities and [launcher guards](../../operations/hermes-launch.md).
From outside Hermes request a graceful KubeVirt restart with `Always`
unchanged. Never force it. Expect downtime. Verify a new VMI and reopen
forwarding for recovery if needed. Use the [planned stop](#stop-or-recover)
for disk replacement or a rebuild instead.

After restart repeat the filter checks. Check `ip -br link`, `ip -br addr`,
`ip route` and `resolvectl status`. Expect both pinned MACs, only
`192.168.1.243/24` on `hermeslan`, a connected LAN route and unchanged
primary default route and DNS. From the LAN use the operator key and pin.

```sh
ssh -o HostKeyAlias=hermes-workstation -o StrictHostKeyChecking=yes hermes@192.168.1.243
```

Require rejection of root, passwords and unknown keys. Check that 9120,
display, development and published container ports are unreachable from
the LAN. Recheck [private access and DNS](#enroll-private-access), no new
tailnet route, [kubectl](#cluster-operations), projects, trusted Webapp
HTTPS and guest health. Resume capture and verify a fresh post-boot export.
Check private `hermes-ssh.edgard.org` A/TXT ownership and repeat pinned SSH
by name before switching clients.
Use the verified IP if DNS is unavailable.

On exposure halt externally immediately. Withdraw any alias and verify
A/TXT cleanup. With the VM halted and launcher gone remove both `lan`
entries through Git. Restart on masquerade alone, preserving disks, claims
and keys. Verify original access, backup and closed LAN ports before
releasing the reservation or retiring the NAD. Keep guest protection until
detached. For permanent removal stop applying the LAN tasks, disable
`hermes-lan.service`, remove only its managed files and runtime link,
reload systemd and delete only `table inet hermes_lan`.

## Enroll private access

Before applying the [tailnet policy](../../../../terraform/tailscale.tf),
verify in the Tailscale admin console that the operator is the tailnet
owner and that both clients belong to that account and are untagged.
If the owner differs, stop and narrow the policy to the verified operator
identity before rollout. After applying, enroll interactively as `debian`.
Confirm the correct machine and tag in Tailscale.

```sh
sudo tailscale up --hostname=hermes --advertise-tags=tag:hermes --accept-dns=false
```

Keep the guest's cluster DNS resolver for the private metrics Service.
Debian's generated network profile matches the first-boot MAC. Keep that
address fixed in the VM. The guest role sets `Domains=~cluster.local` and
`DNSDefaultRoute=yes` on that link. Verify both
`getent hosts victoria-metrics.platform-system.svc.cluster.local` and
`getent hosts deb.debian.org` after a restart.
Keep Serve, Funnel and Tailscale SSH off. Use `ssh hermes-tailnet` on a Mac
with MagicDNS. The `hermes` alias uses the local forward. Check the same
host key on both paths. Confirm the operator can reconnect before
closing the forwarded connection. Test denial from another tailnet identity.
Check that a client inside the cluster without an authorized SSH key cannot
log in. Test LAN and cluster reachability from the guest with an approved,
non-sensitive endpoint on each network. Treat reachable services as exposed
to the agent.

### Owner settings and plugins

The [guest role](../../../../ansible/roles/hermes_guest/tasks/user.yml)
creates `~/.hermes/config.yaml` once as `hermes` with mode `0600`. Later
runs leave the profile alone. The signed-in owner can change approvals
and other profile settings in the Webapp. The [initial profile](../../../../ansible/roles/hermes_guest/files/hermes.yml)
turns ordinary prompts off and explicitly approves cron, single-query and
unattended actions. Turning interactive prompts back on does not reset
those three choices. Restrict who can trigger work: jobs run with the
[workstation account's access](../../architecture/secrets.md#hermes-cluster-access).
Restored schedules stay paused until reviewed. If a change says “managed
by your administrator”, check for a
[managed setting](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/apps/docs/content/en/user-guide/managed-scope.md)
in `/etc/hermes/config.yaml`. A key there overrides the profile regardless
of file ownership.

Use **Capabilities → Plugins** to browse or install plugins. Review the
[plugin source and requested capabilities](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/apps/docs/content/en/user-guide/desktop.md#L888-L923)
before installation. Plugin code can use the workstation account's files
and credentials. Keep the profile and plugin directories owned by `hermes`.

Before first sign-in the role installs and enables the [pinned catalog plugins](../../../../ansible/roles/hermes_guest/defaults/main.yml).
Verify the enabled list and reconnect any needed accounts manually.
After successful provisioning, subsequent runs preserve owner removals,
updates and preference changes. Change the initial profile or plugin list
in Git for defaults that should survive a fresh installation. On interrupted
installs check the Git revision and enablement before retrying: an existing
`plugin.yaml` skips the install even if activation failed.

### Adaptive effort

The [initial profile](../../../../ansible/roles/hermes_guest/files/hermes.yml)
keeps medium as the main chat default. With optional Jev scoring, Hermes can choose
low through high for each new Astra turn and reuse that choice across tool
calls. ChatGPT still answers on Codex Responses. Missing credentials,
timeouts or invalid scores leave the incoming effort intact, including
on a failed-goal retry. Escalation needs a usable decision first.
The [plugin settings](https://github.com/atostivint/hermes-adaptive-effort/blob/cab51fc826307e44d7c419d4461bc5bba481de76/docs/CONFIGURATION.md)
cap repeated tool errors and local failed-goal retries at high. Even a
judge error can trigger a retry. Dynamic trials are off. Other routes may
still be scored. Scoring skips registered subagents. Scheduled jobs can
run as parent turns and expose their assembled prompts. A goal retry is
a new scored turn, not an extra vote. Background tasks need not be registered
children. [Auxiliary effort](#independent-model-sessions) depends on Hermes
task defaults and explicit caller choices. Do not infer it from chat effort.
Codex CLI and Plan mode retain independent medium defaults.

Use `/hae off here` before sensitive or manual work and check `/hae status`.
Detected manual changes suspend adaptation, but first observations and
values matching the last observed or applied effort can go unnoticed.
Resume with `/hae auto here`. Chat overrides persist across process commands.
Clear one with `/hae default here`.

For an existing VM, stage the keyless migration as `hermes` from the
reviewed checkout with its locked Python environment. Privately record
prior plugin state, confirm `TYPESAFE_API_KEY` is absent and verify the
[model and fallback settings](#independent-model-sessions). Check the entire
`plugins.entries.hermes-adaptive-effort` entry against the initial profile.
Stop on any conflict, including extra keys, different types or a different
installed revision. Skip these writes for an identical entry. Only for an
absent entry run the following, stopping on any error.

```sh
settings=$(.venv/bin/python -c '
import json, yaml
with open("ansible/roles/hermes_guest/files/hermes.yml") as source:
    entry = yaml.safe_load(source)["plugins"]["entries"]["hermes-adaptive-effort"]
print(json.dumps(entry["settings"]))') &&
  hermes config set plugins.entries.hermes-adaptive-effort.settings "$settings"
```

Verify the resulting entry including integer zeros, booleans and the
string `"off"` before enablement. For a missing plugin run

```sh
hermes plugins install hermes-adaptive-effort --ref cab51fc826307e44d7c419d4461bc5bba481de76 --yes-deps --enable
```

For an identical installation enable only if needed with
`hermes plugins enable hermes-adaptive-effort`. Compare
`git -C ~/.hermes/plugins/hermes-adaptive-effort rev-parse HEAD` with
the [pin](../../../../ansible/roles/hermes_guest/defaults/main.yml) and
check `hermes plugins list --enabled --plain`. Leave the provisioning
marker, other plugins, sessions and schedules alone.

At idle, from independent SSH, restart with
`systemctl --user restart hermes-gateway.service`, verify
[one gateway](#one-gateway-for-mac-and-phone) and reopen CLI sessions.
Check keyless startup and, with ChatGPT approval, medium on a synthetic
turn before enrollment. Stop the service at idle before key changes or
rollback and start it afterwards. Never stop the gateway from an active agent session.

#### Enroll or remove Jev

Enrollment can add cost, latency and cache replay. Jev receives up to
4,000 characters of current task text, including pasted content, plus
scoring instructions and choices. Earlier dialogue, target context and
continuation classification are off. The plugin does not promise provider
non-retention or redact pasted secrets. Review scheduled work and plugin
access first. Even with scoring off, an explicit probe sends probe text.

Only with operator approval, use a private, unrecorded Mac shell with
tracing off and [1Password sign-in](../../operations/secrets-maintenance.md#setup-without-cluster-access).
Set `JEV_FIELD` to the secret reference for just `TYPESAFE_API_KEY`.
Verify the SSH pin and default Hermes home. Require an absent or
`hermes`-owned mode `0600` regular `~/.hermes/.env`. For enrollment or
rotation use the [Hermes helper](https://github.com/NousResearch/hermes-agent/blob/4f19896848cf7d09d934ec99c12f1c2e6c7de6ec/hermes_cli/config.py)
from its selected Python environment. Keep the value out of arguments,
history, chat, logs, diagnostics, Git and backups.

```sh
(
  set +x
  set -o pipefail
  unset jev_value
  jev_value=$(op read --no-newline "${JEV_FIELD:?Set the field reference}") || exit 1
  builtin printf %s "$jev_value" |
  ssh -T -o StrictHostKeyChecking=yes hermes@hermes 'umask 077
    cd ~/.hermes/hermes-agent || exit 1
    py=$(python3 -c "from pathlib import Path; from pm.environments import selected_venv, venv_python; print(venv_python(selected_venv(Path.cwd())))") || exit 1
    "$py" -I -c "
import sys
from hermes_cli.config import require_env_writable, save_env_value
value = sys.stdin.read()
if not value or len(value.split()) != 1 or value.strip() != value:
    sys.exit(1)
require_env_writable(\"TYPESAFE_API_KEY\", \"set\")
save_env_value(\"TYPESAFE_API_KEY\", value)
" >/dev/null 2>&1'
)
```

Stop on failure. Verify permissions and key presence without displaying
values. After startup check `/hae status` on synthetic easy and hard turns
in one chat. Compare `/hae cache`, latency, reasoning usage and Jev
requests against the same synthetic tasks at fixed medium. A rate limit
can cause a retry. Revoke the old key after rotation. Enroll afresh after SSD
recovery. Never restore the environment file.

To withdraw, revoke the key and run as `hermes` with the gateway stopped

```sh
hermes config unset TYPESAFE_API_KEY
```

For rollback run `hermes plugins disable hermes-adaptive-effort`, uninstall
only a newly added plugin and restore only its previous entry and enablement.
After startup confirm medium and no scorer traffic. Revert fresh defaults
separately in Git.

### Independent model sessions

Use a private, interactive SSH session as `hermes`. Confirm the
[initial settings](../../../../ansible/roles/hermes_guest/files/hermes.yml)
in the profile before either sign-in. They select the provider,
[disable borrowing](https://hermesagent.com/docs/user-guide/security#borrowed-cli-logins-codex-cli-claude-code)
and clear fallback chains. Keep inference keys and paid tools out of the guest.
[Optional Jev scoring](#adaptive-effort) is the only API key exception. The two ChatGPT logins can share plan limits.

The [Hermes profile](../../../../ansible/roles/hermes_guest/files/hermes.yml)
and [guest Codex configuration](../../../../ansible/roles/hermes_guest/tasks/user.yml)
seed the same model. Main chat, Codex CLI and Plan mode each default to
medium independently. Hermes subagents and scheduled jobs inherit the main
model unless overridden.

Fresh profiles set only `auxiliary.free_only: true` for
[auxiliary tasks](https://hermesagent.com/docs/user-guide/configuration#auxiliary-models).
In an offline check of installed [Hermes v1.1.2](https://github.com/NousResearch/hermes-agent/blob/v1.1.2/agent/auxiliary_client.py)
without a caller override, passing `_get_task_extra_body` into
`_responses_fields_from_extra_body` produced `reasoning.effort: medium`
with the old pin and no task effort field with the pin omitted. This checks
field conversion only. The [guest role](../../../../ansible/roles/hermes_guest/defaults/main.yml)
pins v1.1.1. Callers can override task defaults. For example,
[automatic titles](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/agent/title_generator.py#L656-L673)
explicitly request disabled reasoning.

Check the Hermes and Codex defaults after sign-in. Reprovisioning preserves
existing preferences.

1. Run `hermes model`, choose [ChatGPT or Codex Subscription](https://hermesagent.com/docs/integrations/providers)
   and confirm the seeded model and effort are available on the account.
   Decline all credential imports. Authorize a fresh session in your own browser.
2. Run `codex login --device-auth` separately. Use the
   [device login](https://learn.chatgpt.com/docs/auth#login-on-headless-devices)
   only when enabled by the account or organization. For browser login,
   reconnect with `ssh -L 1455:localhost:1455 hermes` and run
   `hermes auth add openai-codex --browser` or `codex login` one at a time.
3. Check `hermes auth list openai-codex` and `codex login status` privately.
   Verify each with a small request. Never paste device codes into chat,
   print credential files, transfer tokens or record sign-in transcripts.
   For an expired grant, repeat only that tool's login. Use
   `hermes auth add openai-codex` for Hermes. On quota exhaustion stop and
   wait for the reset. During the pilot test a missing session for one tool
   at a time and verify it requests reauthorization while the other works.

#### Remove legacy auxiliary effort pins

This is optional. As `hermes`, privately review `~/.hermes/config.yaml`.
Stop if the YAML is ambiguous or `auxiliary.free_only` is missing or differs
from `true`. Only the following [formerly seeded tasks](https://github.com/edgard/home-ops/blob/8f9ff2dc3556d811debef546f80ac68b3fdfa64c/ansible/roles/hermes_guest/files/hermes.yml)
under `auxiliary` are eligible for removal of `reasoning_effort` —
`vision`, `compression`, `approval`, `mcp`, `title_generation`,
`tts_audio_tags`, `voice_chat`, `triage_specifier`, `kanban_decomposer`,
`profile_describer`, `goal_judge`, `group_router`, `curator` and `monitor`.

Confirm each path individually with the owner. An intentional choice of
medium looks identical to the seed. Privately record only confirmed paths
and their prior values. Recheck before each edit and skip absent keys,
unconfirmed choices and anything except the exact string `medium`, including
on repeat runs.

- If the entire task map is exactly `{reasoning_effort: medium}`, remove
  that map with `hermes config unset auxiliary.vision`.
- If the task has sibling settings, remove only the effort key with
  `hermes config unset auxiliary.vision.reasoning_effort`.

Substitute the confirmed task name for `vision`. Review the diff privately
after each edit. Preserve comments, ownership, mode `0600`, sibling settings
and all unrelated values. Undo any incidental rewrites before continuing.
Reload Hermes and verify free-only routing and the selected omissions.

For rollback, restore only recorded removals where the effort key is still
absent, for example `hermes config set auxiliary.vision.reasoning_effort medium`.
Keep later edits and stop on conflicts. Review the diff, reload and verify
the restored values. Revert the seed separately for future profiles.

### One gateway for Mac and phone

Use the [private HTTPS route](../../../../apps/workstations/hermes/manifests/hermes.httproute.yaml)
for browsers, Desktop and Mobile. The [Service](../../../../apps/workstations/hermes/manifests/hermes.service.yaml)
and [VM](../../../../apps/workstations/hermes/values.yaml) forward SSH and
the Webapp separately. The shared Gateway's SSH listener belongs to Forgejo.

Use Nous only for Webapp sign-in. Keep the model on `openai-codex`.
Do not enroll the VM in Nous through the CLI, the Webapp registration
command or Desktop's Web Access setup. Those flows can require a separate
provider login. The [fresh profile](../../../../ansible/roles/hermes_guest/files/hermes.yml)
disables [automatic guest credentials](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/hermes_cli/anon_auth.py#L1-L15)
and leaves Webapp access off until the client ID is set.

On a new SSD, finish the [profile restore](../backup-system/backup-checks.md#confirm-the-offsite-generation)
first if applicable. In the operator's [Nous Local Dashboards](https://portal.nousresearch.com/local-dashboards),
find the entry with redirect URI `https://hermes.edgard.org/auth/callback`.
Reuse it or choose **Register Dashboard** with that exact URI if absent.
Use **Copy client ID** to get the complete `agent:…` value for
[manual configuration](https://hermesagent.com/docs/user-guide/features/webapp-auth#managing-registrations-in-nous-portal).
Keep it out of Git. As `hermes` on the VM, run `read -r DASHBOARD_CLIENT_ID`,
paste the ID and press Enter. Then configure and start the gateway once.

```sh
hermes config set dashboard.oauth.client_id "${DASHBOARD_CLIENT_ID:?Missing client ID}" &&
  hermes config set webapp.enabled true &&
  hermes webapp --build-only &&
  hermes gateway install &&
  hermes gateway start
```

On a retained SSD, keep a working registration. An existing
`~/.hermes/webapp/sign-in-registration.json` takes precedence over the
[configured client](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/plugins/dashboard_auth/nous/__init__.py#L205-L226).
Do not reinstall an existing service. After changing settings, drain work
and run `hermes gateway restart --detach` when ready to resume.

Check `hermes gateway status` and `hermes webapp --status`.
Require a single active `hermes-gateway.service` in `systemctl --user`.
Verify the [Webapp bind address](../../../../ansible/roles/hermes_guest/files/hermes.yml)
matches the guest's masquerade interface. Hermes also opens a
[loopback socket](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/gateway/webapp_listener.py#L3-L13)
for the CLI and health reporter. Check `ss -lnt` for unexpected listeners,
including VNC and browser debugging. From a connected client, check
that a cookie-free request to a protected endpoint returns HTTP 401.

```sh
ORIGIN=https://hermes.edgard.org
curl -sS -o /dev/null -w '%{http_code}\n' "$ORIGIN/api/sessions"
```

Verify the Nous redirect uses `$ORIGIN/auth/callback`, requests only
`agent_dashboard:access` and sets a secure session cookie on return.
Check denial with a different Nous account. Repeat the two model status
checks after restart. Follow the [credential checks](../../architecture/secrets.md#workstation-sign-ins)
after signing in from the Mac and phone.

To move an existing installation, sync the VM template and check the bind
address, port and trusted proxies in the existing profile. A forwarding
change requires a new VM instance. Hold capture,
drain work and power off cleanly with `Always` enabled. Verify the new
instance's ports and SSH host key. Match `webapp.public_url` and the
dashboard client's callback to the new origin. Retire the previous Serve
mapping after verifying the new route. For rollback restore the previous
mapping, origin and matching dashboard client, then restart the gateway. Confirm
a fresh [post-boot capture](../backup-system/backup-checks.md#hermes-ssd-export)
and resume the normal schedule. Check both the source timestamp and
Job success against boot. A successful transfer of pre-boot state is not
coverage. See [the V2 rollout sequence](../backup-system/backup-checks.md#hermes-ssd-export)
when changing exporter or reader.

On both devices sign in to the same origin. On
[Hermes Desktop](https://hermesagent.com/docs/user-guide/desktop), choose
Settings → Machines → Saved connections → Add connection → Remote machine.
In [Hermes Mobile](https://hermesagent.com/docs/user-guide/mobile) choose
Connect to a Self-Hosted Server → Direct. Start a conversation on the Mac,
continue on the phone and disconnect both during a
harmless job. Verify the result in that conversation after reconnecting.

## Share the screen

Check `hermes computer-use status` and `hermes tools list`. The latter
also works over noninteractive SSH. Use `hermes tools --summary` in an
interactive terminal to check other platforms. Ensure Computer Use and
the local browser are enabled for the active agent. Use
`hermes tools` to enable either if needed. Open
[Agent Screen](https://hermesagent.com/docs/user-guide/features/bot-screen)
in Desktop. The [screen service](../../../../ansible/roles/hermes_guest/files/hermes-screen.service)
starts Xfce through the lingering user manager before the gateway. Both
check the projects mount. Restarting the gateway leaves the desktop running.
Allow up to 90 seconds for initial clock synchronization. A clock step can
change the [launcher start time Hermes checks](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/bots/desktop/runtime.py#L173-L195)
and make a running screen appear stopped. Startup proceeds if the wait expires.
Check `hermes computer-use screen status` for the actual display. The unit
reports whether the start command succeeded. To recreate a stopped screen,
run `systemctl --user restart hermes-screen.service` as `hermes`.

Use **Take over** to complete a disposable browser sign-in. Only browser
and Computer Use calls pause. Stop other same-user activity before entering
anything sensitive. If the viewer disconnects, reconnect and check who has
control. Choose **Hand back** and explicitly ask Hermes to continue. Test
a persistent cookie across browser and guest restarts. Download a sample
document, edit it graphically in LibreOffice and reopen the saved copy from
`~/Documents` after disconnecting. Keep the VNC socket and browser profile
private to the guest.

## Share a checkout

As `hermes`, use one clone per repository and one named branch and worktree
per concurrent task. Avoid the [automatic worktree cleanup paths](https://hermesagent.com/docs/user-guide/git-worktrees).
For a disposable test, set `REPO_URL` to a public sample repository, then run

```sh
set -e
hermes-check-projects
cd /srv/projects
mkdir -p repos worktrees
time git clone "$REPO_URL" repos/pilot
git -C repos/pilot worktree add -b pilot-a ../../worktrees/pilot-a HEAD
git -C repos/pilot worktree add -b pilot-b ../../worktrees/pilot-b HEAD
cd worktrees/pilot-a
time git status
codex exec --sandbox workspace-write 'Review this checkout and report one small test improvement.'
```

From the first worktree, use the [Codex skill](https://hermesagent.com/docs/user-guide/skills/bundled/autonomous-ai-agents/autonomous-ai-agents-codex)
through the running gateway.

```sh
systemctl --user is-active --quiet hermes-gateway.service && \
  hermes chat --cli --skills codex --in "$PWD"
```

Ask Hermes to run `codex exec --sandbox workspace-write` in that absolute
directory for one small edit. For a foreground terminal call set `pty=false`.
Leave a different edit in the second worktree and confirm it is unchanged.
Keep Codex approvals on request. On sandbox failure stop,
report the error and repair the sandbox. Never retry with unrestricted
access. Have Hermes run approved builds separately. Time a representative
build and use an isolated Compose project with loopback-only published
ports. Test the app in guest Chromium, then remove the pilot containers
with `docker compose -p hermes-pilot down` from the directory where you ran
`docker compose -p hermes-pilot up -d`. Request approval before publishing.

On the Mac, use the verified SSH alias for the daily account. Compare the
branch, status and diff with what Hermes sees in the same directory.

```sh
ssh hermes 'codex --version && hermes-check-projects &&
  cd /srv/projects/worktrees/pilot-a && git status --short --branch && git diff'
```

For Codex on the Mac, choose the alias under
[Connections](https://learn.chatgpt.com/docs/remote-connections) and open
that guest worktree. Files are shared. Agent transcripts and sessions
remain independent.

## Upgrade and recover

Schedule a hold, verify a recent export and save any open documents.
Finish running work. As `hermes`, run
`systemctl --user stop hermes-gateway.service hermes-screen.service`.
Stopping the gateway alone leaves the screen running.
Review [version pins](../../../../ansible/roles/hermes_guest/defaults/main.yml)
and [package sources](../../../../ansible/roles/hermes_guest/tasks/packages.yml).
Update the release commit and installer SHA-256 together. Verify Node.js and
mise hashes against their upstream artifacts. Rerun provisioning to patch
in place. Reboot for kernel changes. Otherwise run
`systemctl --user start hermes-screen.service hermes-gateway.service`.
Check the result as `hermes` after either path.

```sh
hermes-check-projects
systemctl --user is-active docker.service hermes-screen.service hermes-gateway.service
hermes computer-use screen status
hermes webapp --status
hermes auth list openai-codex
codex login status
```

Require three active units, a running screen, a reachable Webapp and both
logins. Repeat backup and sandbox checks before ending the hold. A fresh SSD
requires fresh logins. Re-clone projects if their disk was lost.

## Stop or recover

Drain tasks, stop scheduled activity, and capture a final verified SSD
export and Kopia snapshot while reachable. Suspend only the Hermes job.
Stop the gateway, screen and rootless Docker, then reconcile `Halted`. Verify
there is no VMI or running launcher and that both PVs still say `Retain`.
If unreachable, record the last verified snapshot and mirror instead of
claiming a final capture. Disable the guest's tailnet device and credentials
as needed. Keep shared backups, other workstation alerts and Dot running.

For either disk loss, first [replace only the failed disk](../../operations/hermes-launch.md#replace-one-lost-disk).
After SSD loss rebuild Debian, restore a [checked export](../backup-system/backup-checks.md#hermes-ssd-export)
with services stopped, repeat the [model sign-ins](#independent-model-sessions)
and configure the [Webapp client](#one-gateway-for-mac-and-phone). After projects loss keep the SSD,
provision fresh ext4, update the UUID through guest provisioning, then
re-clone repositories. Require one gateway, a fresh post-boot capture and a
verified B2 restore before enabling `Always`.

## Sources

- [Guest playbook](../../../../ansible/playbooks/hermes-guest.yml)
- [Mount checks](../../../../ansible/roles/hermes_guest/tasks/projects.yml)
- [Daily tools and services](../../../../ansible/roles/hermes_guest/tasks/user.yml)
- [Tailscale policy](../../../../terraform/tailscale.tf)

## Related pages

- [Networking](../../architecture/networking.md)
- [Credentials](../../architecture/secrets.md)
- [Monitoring](../../architecture/uptime.md)
