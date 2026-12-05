# Home Ops agent workflow

Purpose: repository conventions for people and agents changing the homelab.
Status: current. Reviewed against: `41fab18e` and this revision.
Paths in this page are relative to the repository root.

GitOps Talos Kubernetes homelab (single-node, local-only). Changes via PR only.
**Tech**: Talos • K8s • Argo CD • Envoy Gateway • External Secrets (1Password SDK) •
Grafana • VictoriaMetrics • Helm • Ansible • Terraform

## Local setup

On macOS, install the development tools and synchronize the checkout.

```sh
brew install go-task uv python@3.14 helm opentofu yamlfmt pluto kubeconform actionlint shellcheck
task deps
```

When changing Python dependencies in `pyproject.toml`, update `uv.lock`
with `uv lock`.

For cluster operations, install the clients with `brew install kubernetes-cli talosctl`
and follow the [1Password CLI setup](operations/secrets-maintenance.md#setup-without-cluster-access).
The [Talos bootstrap procedure](architecture/talos-bootstrap.md#identify-the-node)
lists the node and disk inputs. The [inventory defaults](../../ansible/inventory/group_vars/all.yml)
select the `homelab` cluster and `admin@homelab` context. Use `task --list`
to discover operator tasks and their descriptions.

## Build & Test

- Format: `task fmt`
- Format check: `task fmt:check`
- Dependencies: `task deps` uses Python 3.14 by default (`PYTHON_BIN` override) and synchronizes locked Python dependencies into `.venv` and installs pinned Ansible collections; uv never downloads Python
- Tests: `task test` runs the small serial offline suite in `validation/`
- `task lint` checks YAML, Python, schemas, workflows, Ansible and OpenTofu. It also renders every application and validates Kubernetes resources and data safeguards.
- Complete gate: `task check` runs formatting checks, lint, then the small offline suite once
- Focused native checks: `task lint:yaml`, `task lint:python`, `task lint:config`, `task lint:workflows`, `task lint:ansible`, `task lint:terraform`, `task lint:kubernetes`; focus pytest with `task test -- <path or options>`
- Local prerequisites include OpenTofu and native Kubernetes CLIs. Operators also need the 1Password CLI. See the [test guide](../../validation/README.md)
- Wiki check: `task test -- validation/test_wiki.py` runs pytest checks for local links and app-page coverage
- Native adapters and small `test_*.py` files share `validation/`; pytest never renders charts or simulates lifecycle operations
- Native validators retain syntax, schema, and deprecation checks; pytest owns the small offline checks
- CI runs Format, Lint, and the offline Tests job and requires their combined `Quality Gate`
- Before committing, run `task fmt` followed by `task check`. The native checks fetch charts, schemas and locked providers.
- `task argo:sync [app=<name>]` requests a hard refresh of one Argo CD Application or all Applications. Argo’s automated sync policy applies changes merged into `master`.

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
4. Use focused native checks or `task test -- <path>` while iterating. Run
   `task fmt` and `task check` before commit or PR update.

For repository questions and durable source ingests, follow the
[wiki query, ingest, and review workflow](AGENTS.md). A query starts at the
index; wiki pages guide navigation, while current configuration and tests
settle current facts.

## Project Layout

```
apps/<category>/<app>/{app.yaml,values.yaml,manifests/}
argocd/appsets/          # Auto-discovers apps/*/*/app.yaml
ansible/                 # Local orchestration, inventory, roles, role defaults, and Talos bootstrap inputs
terraform/               # Cloudflare/Tailscale infra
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

The [ApplicationSet](../../argocd/appsets/apps.appset.yaml) assigns wave `0` when an app omits `sync.wave`, as [Velero](../../apps/backup-system/velero/app.yaml) does. Negative waves order dependencies such as cert-manager, the Envoy Gateway CRDs and controller, and k8tz ahead of ordinary workloads.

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
- Validation split:
  - Native validators own standard syntax, schema, formatting, and deprecation requirements
  - Python dependencies and tools are declared in `pyproject.toml` and locked in `uv.lock`; the supported Python range is manually managed
  - yamlfmt owns YAML formatting, Ruff owns Python/import formatting, and OpenTofu owns Terraform formatting
  - `task check` runs formatting checks, native lint, and the small offline suite once; CI uses the same commands in three jobs
  - Small offline assertions read sources directly or test production secret/schema functions; lifecycle simulations are retired
  - Assert operational invariants and cross-file relationships, not duplicated versions, task names, positions, comments, or equivalent source spelling
  - Preserve runtime assertions for operator inputs and live state; offline tests supplement them
  - The [test guide](../../validation/README.md) defines which permanent checks may remain
- Kubernetes target version comes from `apps/platform-system/tuppr/manifests/tuppr-kubernetes.kubernetesupgrade.yaml`
- Talos target version comes from `apps/platform-system/tuppr/manifests/tuppr-talos.talosupgrade.yaml`; Tuppr applies both upgrade types after GitOps sync
- The native Kubernetes adapter owns a private temporary workspace and runs Helm,
  kubeconform, and Pluto serially; served CRD schemas retain precedence. No
  pytest rendering fixtures, worker locks, or shared snapshots remain.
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
- Tailscale: VPN networking (192.168.1.0/24)

## Gotchas

- Local + Tailscale only (192.168.1.0/24)
- Single-node → `replicas: 1`, `strategy: Recreate`
- s6-overlay: run as root + SETUID/SETGID; ports <1024: +NET_BIND_SERVICE
- Never commit directly to `master`

## Git Workflow

1. Branch from `master` with descriptive name
2. Verify changes during implementation; retain only justified minimal permanent checks
3. Run `task check` before committing
4. All changes via PR only
5. Force pushes allowed only on feature branches using `--force-with-lease`

## Sources

- [Taskfile](../../Taskfile.yaml) defines the CLI commands and local gates.
- [pytest configuration](../../pyproject.toml) defines the serial offline test suite.
- [Pull request workflow](../../.github/workflows/ci.yml) defines the CI jobs.
- [Pull request template](../../.github/pull_request_template.md) prompts for wiki impact.
- [ApplicationSet](../../argocd/appsets/apps.appset.yaml) defines app discovery.
- [VictoriaMetrics scrapes](../../apps/platform-system/victoria-metrics/manifests/victoria-metrics-scrape.configmap.yaml) define application Service discovery and explicit infrastructure probes.

## Related pages

- [Architecture overview](architecture/gitops-delivery.md)
- [Validation](architecture/validation.md)
- [Source catalog](sources.md)
