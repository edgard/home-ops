# Home Ops agent workflow

Purpose: repository conventions for people and agents changing the homelab.
Status: current. Reviewed against: `031d313c` and this revision.
Paths in this page are relative to the repository root.

GitOps Talos Kubernetes homelab (single-node, local-only). Changes via PR only.
**Tech**: Talos • K8s • Argo CD • Envoy Gateway • External Secrets (1Password SDK) •
Grafana • VictoriaMetrics • Helm • Ansible • Terraform

## Local setup

On macOS, install the development tools and synchronize the checkout.

```sh
brew install go-task uv python@3.14 helm opentofu yamlfmt pluto kubeconform actionlint shellcheck kubectl jq
task deps
```

`task deps` installs the pinned go-jsonnet CLI under `.venv/bin`. Run
`task deps:jsonnet` to refresh it separately. Preserve this environment
before offline recovery. Check the repo-server's go-jsonnet dependency
on Argo upgrades. Update the single [renderer pin](../../validation/configmaps.py)
and all platform archive checksums in [Task](../../Taskfile.yaml). Run
`task deps:jsonnet` and `task generate:check` before refreshing recovery tooling.

If Ansible skips duplicate plugin files, check that the checkout's
`.venv` is idle and that you can restore its locked packages and verified
renderer before moving it aside privately. Rebuild at the original path
with `uv sync --locked --python python3.14` and `task deps:jsonnet` when
the required collections already exist. Check Ansible playbook syntax,
`task generate:check` and both [offline recovery renders](operations/velero-recovery.md)
before discarding the old environment. Restore it at its original path
if verification fails. Preserve local-only files and operator settings.

When changing Python dependencies in `pyproject.toml`, update `uv.lock`
with `uv lock`.

For cluster operations, install the clients with `brew install kubernetes-cli talosctl`
and follow the [1Password CLI setup](operations/secrets-maintenance.md#setup-without-cluster-access).
The [Talos bootstrap procedure](architecture/talos-bootstrap.md#identify-the-node)
lists the node and disk inputs. The [inventory defaults](../../ansible/inventory/group_vars/all.yml)
select the `homelab` cluster and `admin@homelab` context. Use `task --list`
to discover operator tasks and their descriptions.

## Build & Test

Run `task fmt` then `task check` before committing. The gate checks formatting,
runs native linters, renders the applications and runs the serial offline suite.
It downloads charts, schemas and locked providers. The [validation guide](../../validation/README.md)
lists focused commands and prerequisites. Use `task test -- validation/test_wiki.py`
for wiki links and application coverage.

`task argo:sync [app=<name>]` requests a hard refresh of one Argo CD Application or all Applications. Argo’s automated sync policy applies changes merged into `master`.

## Developer Loop

1. Read the relevant pages from [the wiki index](index.md) and follow their
   source links before changing a repository contract.
2. Make a small change and use targeted verification during implementation.
   Follow the [temporary files rule](../../AGENTS.md#temporary-files) for
   one-off work. Record verification results in the PR and use the
   [validation guide](../../validation/README.md#permanent-checks) to decide
   which tests belong in the repository.
3. Recheck affected wiki explanations. Update them in the same PR when the
   change alters their meaning; a version-only bump does not require prose
   churn. Record which pages were checked in the PR.

For repository questions and durable source ingests, follow the
[wiki query, ingest, and review workflow](AGENTS.md). A query starts at the
index; wiki pages guide navigation, while current configuration and tests
settle current facts.

### OpenSpec

Codex and Pi share the [OpenSpec skills](../../.agents/skills) checked into
this repository. Keep the `openspec` CLI on your PATH. A fresh checkout needs
no global skills or initialization. Use `$openspec` in Codex or
`/skill:openspec` in Pi after trusting the checkout.

After upgrading the CLI, preview changes with `openspec update --dry-run`.
Run `openspec update` to refresh the skills and review the diff before
committing. To regenerate the shared set explicitly, run
`openspec init --scope project --tools codex,pi --profile core` at the repo root.

When planning with OpenSpec, read the relevant pages from the [wiki index](index.md)
and name any affected pages in the change's tasks. During implementation, update
pages whose explanation changes in the same PR. Record the pages checked or
updated under **Documentation** in the [shared PR template](https://github.com/edgard/.github/blob/master/.github/pull_request_template.md).
OpenSpec records agreed behavior and acceptance scenarios in `openspec/specs/`
as changes are archived. Use the wiki for rationale and operator guidance, and
follow its source links to the current manifests and tasks for configuration
facts.

## Project Layout

```
apps/<category>/<app>/{app.yaml,values.yaml,manifests/}
argocd/appsets/          # Auto-discovers apps/*/*/app.yaml
ansible/                 # Local orchestration, inventory, roles, role defaults, and Talos bootstrap inputs
terraform/               # Cloudflare, Tailscale and GitHub
```

## Conventions

### App-Template v5 Structure
Order: `defaultPodOptions → controllers → service → route → persistence → configMaps`

The example below is the ordinary appdata profile. Workloads mounting the
shared media claim use the [shared-media group rule](decisions/shared-media-group.md).

```yaml
defaultPodOptions:
  securityContext:
    fsGroup: 1000
    fsGroupChangePolicy: OnRootMismatch
    runAsGroup: 1000
    runAsNonRoot: true
    runAsUser: 1000
controllers:
  main:
    annotations:
      reloader.stakater.com/auto: "true"
    replicas: 1
    strategy: Recreate
    containers:
      app:
        securityContext:
          allowPrivilegeEscalation: false
          capabilities:
            drop: [ALL]
```

### Common Annotations
- Reloader (controllers): `reloader.stakater.com/auto: "true"`

### Networking
- HTTPRoute → `gateway.platform-system.https`, hostname: `<app>.edgard.org`
- Multus LAN IP (media apps): `k8s.v1.cni.cncf.io/networks: [{"name":"multus-lan-bridge","namespace":"kube-system","ips":["192.168.1.X/24"]}]`

### Monitoring
- Declare application uptime on the frontend Service. Check its opt-in label,
  `http` port, probe URL and release identity when changing the route.
  Keep Jellyfin `/health`, CrossWatch `/healthz` and the explicit storage readiness probe.
- Grafana evaluates uptime and scrape health and delivers Telegram notifications.
  Operators open the uptime dashboard directly in Grafana. All components depend
  on the single node. See [monitoring](architecture/uptime.md) for diagnosis.

### Storage
- Managed appdata uses the default `zfs-appdata` class on `dpool/k8s`.
- Mount the existing `media` claim for shared media and `backup-system/backup-store` for the backup bucket. Verify their mounted ZFS source before writers start.
- Check each new eligible appdata claim appears in Velero’s completed DataUploads and verify its restore path.

### Argo CD sync waves

The [ApplicationSet](../../argocd/appsets/apps.appset.yaml) creates independently
reconciled Applications. Within an Application, resource sync waves order objects
such as the [media volume and claim](../../apps/kube-system/zfs-localpv/manifests).

### ExternalSecret Pattern
`refreshInterval → secretStoreRef (name, kind) → target → data`
Direct reads use `onepassword-store` and a remote key of `<item>/<field>`.

### Resource Naming
- Manifest: `{app}-{descriptor}.{kind}.yaml`
- ExternalSecret: `{app}-[{descriptor}-]credentials`
- HTTPRoute: `{app}`
- PVC: `{app}-{suffix}` or `existingClaim: media`

### Code Standards
- YAML: 2 spaces, `---` on line 1
- Field order: `apiVersion → kind → metadata → spec`
- Metadata order: `name → namespace → labels → annotations`
- Use native validators for syntax, schemas and formatting. Keep live input and state
  checks in the operator path. The [validation guide](../../validation/README.md#development-cycle)
  defines when a permanent offline check belongs in the repository.
- Kubernetes target version comes from `apps/platform-system/tuppr/manifests/tuppr-kubernetes.kubernetesupgrade.yaml`
- Talos target version comes from `apps/platform-system/tuppr/manifests/tuppr-talos.talosupgrade.yaml`; Tuppr applies both upgrade types after GitOps sync
- Ansible roles:
  - Keep operator orchestration in playbooks and roles. Task may launch native
    CLIs such as `op run` to resolve the required credential scope.
    Do not reintroduce a top-level scripts workflow.
  - `tf:plan` and `tf:apply` invoke native OpenTofu through the scoped launcher. `tf:clean` removes local files.
  - Role-owned defaults live in `ansible/roles/*/defaults/main.yml`; inventory vars stay limited to local/site inputs.
  - Prefer `kubernetes.core` with the selected context. Claim creation and storage lock acquisition use `kubectl create` so an existing object causes the request to fail.
  - Operator commands resolve their scoped 1Password references with the signed-in human CLI session. Keep only nonsecret settings in ignored `.envrc`.
  - Talos generation and recovery use the existing `TALOS_SECRETS_YAML` identity from the Homelab vault.
  - Legacy plaintext Talos secrets at `ansible/roles/talos/files/secrets.yaml` remain git-ignored and must not be reintroduced.

## Architecture Overview

GitOps homelab using ArgoCD for deployment synchronization. Apps are auto-discovered from `apps/*/*/app.yaml` metadata files. Platform services bootstrap via Ansible-managed Helm installs that read the same app metadata, infrastructure is managed through Terraform (Cloudflare DNS, Tailscale networking). Single-node cluster with local-only access via Tailscale VPN.

## External Services

- 1Password stores values in the Homelab vault. ESO uses a read-only service account. Operators sign in to the CLI to resolve bootstrap and Terraform inputs.
- The Backblaze B2 S3-compatible backend receives credentials through the Terraform scope.
- Cloudflare: DNS management
- GitHub: [public repository settings](architecture/terraform.md#github-ownership) through OpenTofu
- Tailscale: VPN networking (192.168.1.0/24)

## Gotchas

- Local + Tailscale only (192.168.1.0/24)
- Single-node → `replicas: 1`, `strategy: Recreate`
- s6-overlay: run as root + SETUID/SETGID; ports <1024: +NET_BIND_SERVICE

## Git Workflow

The [shared contribution guide](https://github.com/edgard/.github/blob/master/CONTRIBUTING.md) covers public issues and
pull requests. Use a Conventional Commit PR title for the squash commit.
The [code of conduct](https://github.com/edgard/.github/blob/master/CODE_OF_CONDUCT.md) applies to project discussions.
Follow the [security policy](https://github.com/edgard/.github/blob/master/SECURITY.md) and send
[private reports](https://github.com/edgard/home-ops/security/advisories/new)
to this repository.

Branch from `master` and submit changes through a pull request. If you need
to force-push, use `--force-with-lease` on a feature branch.

## Sources

- [Taskfile](../../Taskfile.yaml) defines the CLI commands and local gates.
- [pytest configuration](../../pyproject.toml) defines the serial offline test suite.
- [Pull request workflow](../../.github/workflows/ci.yml) defines the CI jobs.
- [Shared pull request template](https://github.com/edgard/.github/blob/master/.github/pull_request_template.md) prompts for documentation impact.
- [OpenSpec configuration](../../openspec/config.yaml) sets project scope. The [tool list](../../.agents/skills/.openspec-target) identifies the agents sharing the skills.
- [OpenSpec guide for existing projects](https://github.com/Fission-AI/OpenSpec/blob/main/docs/existing-projects.md) explains how archived changes update the main specs.
- [ApplicationSet](../../argocd/appsets/apps.appset.yaml) defines app discovery.
- [VictoriaMetrics scrapes](../../apps/platform-system/victoria-metrics/manifests/victoria-metrics-scrape.configmap.jsonnet) define application Service discovery and explicit infrastructure probes.

## Related pages

- [Architecture overview](architecture/gitops-delivery.md)
- [Validation](architecture/validation.md)
- [Source catalog](sources.md)
