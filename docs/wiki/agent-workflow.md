# Home Ops agent workflow

Purpose: repository conventions for people and agents changing the homelab.
Status: current. Reviewed against: `f4eb64d2ff3fe6a97a5685871f137e7661c7e131`.
Paths in this page are relative to the repository root.

GitOps Talos Kubernetes homelab (single-node, local-only). Changes via PR only.
**Tech**: Talos • K8s • Argo CD • Envoy Gateway • External Secrets (Bitwarden) •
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
and follow the [SecretSpec and BWS setup](operations/secrets-maintenance.md#setup-without-cluster-access).
The [Talos bootstrap procedure](architecture/talos-bootstrap.md#identify-the-node)
lists the node and disk inputs. The [inventory defaults](../../ansible/inventory/group_vars/all.yml)
select the `homelab` cluster and `admin@homelab` context. Use `task --list`
to discover operator tasks and their descriptions.

## Build & Test

- Format: `task fmt`
- Format check: `task fmt:check`
- Dependencies: `task deps` uses an installed Python matching `pyproject.toml` (`PYTHON_BIN` override) and synchronizes locked Python dependencies into `.venv` and installs pinned Ansible collections; uv never downloads Python
- Tests: `task test` runs the small serial offline suite in `validation/`
- Lint: `task lint` runs native YAML/Python/schema/workflow/Ansible/OpenTofu checks only
- Complete gate: `task check` runs formatting checks, lint, then the small offline suite once
- Focused native checks: `task lint:yaml`, `task lint:python`, `task lint:config`, `task lint:workflows`, `task lint:ansible`, `task lint:terraform`, `task lint:kubernetes`; focus pytest with `task test -- <path or options>`
- Local prerequisites include OpenTofu and native Kubernetes CLIs; SecretSpec/BWS are operator-only prerequisites; see the [test guide](../../validation/README.md)
- Wiki check: `task test -- validation/test_wiki.py` runs pytest checks for local links
- Native adapters and small `test_*.py` files share `validation/`; pytest never renders charts or simulates lifecycle operations
- Native validators retain syntax, schema, and deprecation checks; pytest owns the small offline checks
- CI runs the same `task check` command in one required `Quality Gate` job
- Before commit: `task fmt` followed by `task check`; neither checking nor testing installs dependencies
- Sync ArgoCD app: `task argo:sync [app=<name>]` (GitOps: changes must be committed and pushed to repo first)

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
- Set `frontend: true` in the app descriptor to use the shared Gateway listener and Service uptime settings. Check its opt-in label,
  `http` port, probe URL and release identity when changing the route.
  Keep Jellyfin `/health`, CrossWatch `/healthz` and the explicit storage readiness probe.
- Grafana evaluates uptime and scrape health and delivers Telegram notifications.
  Operators open the uptime dashboard directly in Grafana. All components depend
  on the single node. See [monitoring](architecture/uptime.md) for diagnosis.

### Storage
- Managed appdata uses the default `zfs-appdata` class on `dpool/k8s`.
- Mount the existing `media` claim for shared media and `restic-repo` for the repository. Verify their mounted ZFS source before writers start.
- Include each new appdata claim in its namespace backup and verify its restore path.

### Argo CD sync waves

Descriptors can set a wave annotation on their generated Application. Foundation explicitly orders bootstrap prerequisites and waits for readiness. ApplicationSet reconciles its children independently.

### ExternalSecret Pattern
`refreshInterval → secretStoreRef (name, kind) → target → data`
Store: `external-secrets-store`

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
  - `task check` runs formatting checks, native lint, and the small offline suite once locally and in CI
  - Small offline assertions read sources directly or test production secret/schema functions; lifecycle simulations are retired
  - Assert operational invariants and cross-file relationships, not duplicated versions, task names, positions, comments, or equivalent source spelling
  - Preserve runtime assertions for operator inputs and live state; offline tests supplement them
  - The [test guide](../../validation/README.md) defines which permanent checks may remain
- `sync.wave` defaults to `0`. Keep explicit wave annotations where apps need them.
- Kubernetes target version comes from `apps/platform-system/tuppr/manifests/tuppr-kubernetes.kubernetesupgrade.yaml`
- Talos target version comes from `apps/platform-system/tuppr/manifests/tuppr-talos.talosupgrade.yaml`; Tuppr applies both upgrade types after GitOps sync
- The native Kubernetes adapter owns a private temporary workspace and runs Helm,
  kubeconform, and Pluto serially; served CRD schemas retain precedence. No
  pytest rendering fixtures, worker locks, or shared snapshots remain.
- Ansible roles:
  - Use playbooks for multi-step cluster operations. Task launches OpenTofu through
    SecretSpec and uses kubectl to request an Argo hard refresh.
    Do not reintroduce a top-level scripts workflow.
  - Role-owned defaults live in `ansible/roles/*/defaults/main.yml`; inventory vars stay limited to local/site inputs.
  - Kubernetes operations use `kubernetes.core` modules with `kube_context` inside Ansible.
  - Runtime credentials resolve from Bitwarden through scoped SecretSpec Task commands; the CLI machine token lives in Keychain. Keep only nonsecret settings in ignored `.envrc`.
  - Talos generation uses the existing `TALOS_SECRETS_YAML` identity from SecretSpec. Recovery requires Bitwarden access; the retired Vault workflow is preserved only in history.
  - Legacy plaintext Talos secrets at `ansible/roles/talos/files/secrets.yaml` remain git-ignored and must not be reintroduced.

## Architecture Overview

GitOps homelab using ArgoCD for deployment synchronization. Apps are auto-discovered from `apps/*/*/app.yaml` metadata files. Platform services bootstrap via Ansible-managed Helm installs that read the same app metadata, infrastructure is managed through Terraform (Cloudflare DNS, Tailscale networking). Single-node cluster with local-only access via Tailscale VPN.

## External Services

- Bitwarden: one `home-ops` project with one shared read-only machine account for ESO and CLI commands; scoped SecretSpec supplies bootstrap and Terraform commands.
- Backblaze B2 S3-compatible backend: credentials supplied through the SecretSpec Terraform scope.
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
- [Pull request workflow](../../.github/workflows/ci.yml) defines the required job.
- [Pull request template](../../.github/pull_request_template.md) prompts for wiki impact.
- [ApplicationSet](../../argocd/appsets/apps.appset.yaml) defines app discovery.
- [VictoriaMetrics scrapes](../../apps/platform-system/victoria-metrics/manifests/victoria-metrics-scrape.configmap.yaml) define application Service discovery and explicit infrastructure probes.

## Related pages

- [Architecture overview](architecture/gitops-delivery.md)
- [Validation](architecture/validation.md)
- [Source catalog](sources.md)
