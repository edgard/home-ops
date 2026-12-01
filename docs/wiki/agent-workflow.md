# Home Ops agent workflow

Purpose: how to change and validate this single-node Talos and Argo CD repository.
Status: current. Reviewed against: `fa6ec2d8` and this revision.

## Local setup

Install the tools on macOS and prepare a checkout once.

```sh
brew install go-task uv python@3.14 helm opentofu yamlfmt pluto kubeconform actionlint shellcheck
task deps
```

Run `task deps` again when the lock or Ansible collection requirements change.
uv selects an installed Python satisfying the project metadata. Use `PYTHON_BIN`
to select a compatible interpreter. After editing Python dependencies, run `uv lock`.

## Developer loop

Work on a branch and open a PR against `master`. Start at the [wiki index](index.md)
and follow the source for the change. Run these two commands before committing.

```sh
task fmt
task check
```

CI runs the same full check. For a faster feedback loop while editing, run a focused
`task lint:*` command or `task test -- <path>`. The [validation guide](../../validation/README.md)
lists the checks and the risks that warrant a permanent test. Put one-off fixtures
outside the checkout and record results in the PR. Update any wiki explanation
the change affects. The [wiki conventions](AGENTS.md) cover the monthly review.

## Adding or changing an application

- Use `apps/<namespace>/<app>/app.yaml` for discovery, `values.yaml` for chart
  values and `manifests/` for additional objects. An empty mapping in `app.yaml`
  selects the [shared chart](../../apps/app-template.yaml). An explicit `chart`
  selects another chart. Keep images, hostnames and ports with the app.
- A monitored HTTP app sets `frontend: true` in its descriptor. The shared
  [frontend values](../../apps/frontend-values.yaml) select the Gateway listener
  and probe its route. Override the URL for a dedicated health endpoint.
  Multus LAN addresses and attachments stay with the workloads that use them.
- Use one replica and the Recreate deployment strategy for ordinary appdata
  writers. Include a new managed PVC in its namespace backup. Respect the
  [shared-media ownership rule](decisions/shared-media-group.md) when mounting
  the existing media claim. Use a neighboring app with the same container and
  storage requirements as a starting point.
- Use `external-secrets-store` for application secrets. Keep runtime credentials
  in Bitwarden. Store only nonsecret site settings in the ignored `.envrc`.
- Argo reconciles a merged change. Use `task argo:sync app=<name>` for an explicit
  hard refresh. The [delivery guide](architecture/gitops-delivery.md) describes
  ownership, chart overrides and first-install prerequisites.

## Operator commands

Run `task --list` for available operations. For cluster operations install
`kubectl` and `talosctl` and follow the [operator credential setup](operations/secrets-maintenance.md#setup-without-cluster-access).
Task scopes SecretSpec credentials to the command. Ansible role defaults own
operational settings. The [inventory](../../ansible/inventory/group_vars/all.yml)
owns site inputs and the Kubernetes context. The [Talos runbook](architecture/talos-bootstrap.md)
covers the physical node and disk checks. Tuppr applies merged upgrade targets.

## Sources

- [Contributor instructions](../../AGENTS.md)
- [Task commands](../../Taskfile.yaml) and [PR workflow](../../.github/workflows/ci.yml)
- [ApplicationSet](../../argocd/appsets/apps.appset.yaml)

## Related pages

- [GitOps delivery](architecture/gitops-delivery.md)
- [Monitoring](architecture/uptime.md)
- [Storage](architecture/storage.md)
- [Validation](architecture/validation.md)
