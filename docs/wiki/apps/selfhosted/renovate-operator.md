# Renovate

Purpose: one self-hosted Renovate CronJob maintains dependencies across six public repositories.
Status: current. Reviewed against: `2a23a35a` and this revision.

## Dependencies

The application retains the Argo CD release name `renovate-operator`.
Its app-template chart renders the `renovate-home-ops` CronJob in `selfhosted`.
Each Job reads the [repository list and runner settings](../../../../apps/selfhosted/renovate-operator/values.yaml)
from a read-only ConfigMap at `/config/renovate.yaml`. The ExternalSecret supplies
the GitHub credential. Kubernetes schedules runs in Europe/Warsaw and prevents
overlapping scheduled Jobs.

## Data and recovery

Each Pod uses an `emptyDir` for Renovate's working directory and cache.
Kubernetes discards both when the Pod is removed. GitHub holds dependency
branches and PRs. The next Job can recreate its local state.

## Networking and monitoring

The runner connects to GitHub and the upstream package registries. Inspect
the CronJob's last successful time and its Job logs to diagnose missed updates.

## Operational note

Review generated PR behavior and credentials after changing the runner.

The runner enumerates the six repositories below. Autodiscovery and onboarding
are disabled. Each repository owns its update policy in `.renovate.json` at
the root of its default branch. The mounted configuration adds this filename
ahead of Renovate's standard names and requires a configuration file. Without
a recognized policy, Renovate skips the repository. Keep one policy per
repository. Review changes where the dependencies live.

All six use SHA-pinned actions, rebase stale branches and submit updates
through the required Quality Gate. The runner owns the schedule, credentials
and command allowlist. The shared PR checks validate each policy and extract
dependencies from the committed tree without network access.

| Repository | Update policy |
|---|---|
| [home-ops](../../../../.renovate.json) | The repository rules below govern infrastructure, CI and lockfiles. Review pre-1.0 Python and provider minor upgrades separately. |
| [.github](https://github.com/edgard/.github/blob/master/.renovate.json) | Review changes to shared workflows and actions, including the Task, Syft and Cosign versions in the composite actions. |
| [dotfiles](https://github.com/edgard/dotfiles/blob/master/.renovate.json) and [homepage](https://github.com/edgard/homepage/blob/master/.renovate.json) | Group minor, patch and digest updates to PR workflow actions for automerge. Review majors, Pi npm extensions, homepage Python requirements and the vendored hls.js player manually. |
| [iperf3\_exporter](https://github.com/edgard/iperf3_exporter/blob/master/.renovate.json) | Group direct Go module minor and patch updates for automerge, except for pre-1.0 minor changes requiring separate review. Run `go mod tidy` with module updates. Review the Go directive, Alpine image, CI and release tools manually. |
| [routesmith](https://github.com/edgard/routesmith/blob/master/.renovate.json) | Review Rust crates, Monday Cargo lockfile maintenance, CI and release tools manually. Split pre-1.0 minor upgrades so one incompatible crate cannot block the group. |

The six policies wait three days for routine updates with a release timestamp.
Sources without timestamps stay eligible. Vulnerability alerts bypass the
delay and schedule. Preserve stricter project rules and review majors according
to each repository's policy. Renovate tracks the `# master` comments after
full commit pins to [the shared repository](https://github.com/edgard/.github).
Review changes to the shared actions and workflow together in each consumer.
Compare the pinned revision before merging, especially for release jobs.

The dotfiles regex reads exact npm versions in both strings and source
objects in the Pi settings modifier. The homepage uses the Python requirements
and npm managers. The Actions manager tracks both the Cosign installer and
the `cosign-release` input in the
[shared action](https://github.com/edgard/.github/blob/master/.github/actions/setup-cosign/action.yml).
For Rust updates, check that Cargo resolves the locked dependency graph before
merging.

Routine automerge branches use Tuesday through Sunday. Repository-specific tool
rules cover the exporter's `govulncheck` command, the lint version in its
README and the Rust toolchain in the Routesmith release workflow.
When adding a repository, first merge its policy and check the bot's access.
Then add its name to the runner list. Run `task lint:config` to check the
repository schema and the syntax of both mounted files. CI also runs the
strict global config validator using the image version in the Helm values.
For a local discovery check, run the same Renovate version in the checkout
with `--platform=local --config-file-names=.renovate.json --dry-run=extract`.
Compare the extracted dependencies, including custom matches, before merging.

## Homepage player updates

The homepage pins hls.js in its [npm manifest](https://github.com/edgard/homepage/blob/master/_scripts/package.json)
and lockfile. Only updates to that dependency request the post-upgrade command
`python3 -I -S /config/vendor-hls.py`. The global allowlist matches this exact
command. Renovate installs Python on demand in its slim image. The read-only
ConfigMap supplies the script. Keep shell execution disabled and keep checkout
scripts out of the allowlist.

The helper verifies the npm archive against the lockfile's SHA-512 digest,
copies the player and notice, preserves the Apache terms and refreshes the
cache key and browser integrity hash. Review the three generated files alongside
the npm changes. If the helper fails, inspect the archive layout, declared
license and the script tag. Run `task setup` and `task check` in the homepage
checkout before merging. See the [player instructions](https://github.com/edgard/homepage#webcam-player-updates).

## Home-ops policy

The [repository Renovate configuration](../../../../.renovate.json) combines
built-in managers for Actions, Python project metadata/uv locks, Ansible
collections and the Talos bootstrap image, Terraform/provider locks, and
Kubernetes and Helm values images. The Actions manager also reads the uv,
Helm, and OpenTofu inputs in the CI toolchain.
The Dependency Dashboard is disabled. Track updates in GitHub pull requests.

Two custom managers read the Helm chart pins from ApplicationSet inputs and
the annotated versions and image tags elsewhere. Put a `# renovate:` comment
directly above the matching key for upgrade targets, remaining CI tool pins
or the storage inspection image. When moving a pin, check its manager's file patterns and compare the dependencies
reported by a local extraction dry run.

Use version tags for container images. In app-template values, set
`image.repository` and `image.tag` and omit the digest. The Helm values
manager tracks the tag. GitHub Actions keep their separate commit pins.

Talos updates cover both the machine-config installer and the TalosUpgrade
target in one dedicated release PR, including patches. The group requires both
dependencies, and the [installer contract](../../decisions/talos-image-factory.md)
keeps their versions aligned. Tuppr handles the rollout after a target merges.
See the [Tuppr runbook](../platform-system/tuppr.md) for its timing.
Envoy Gateway controller and CRD chart upgrades share a manually reviewed PR.
The CRD chart also carries the standard Gateway API schemas and their admission policy.

Routine dependency updates and scheduled lockfile refreshes are eligible for
automerge through the required [Quality Gate](../../architecture/validation.md).
The [CronJob](../../../../apps/selfhosted/renovate-operator/values.yaml)
runs several times each morning. If one PR merges while another is still in CI,
Renovate can rebase the eligible branch onto `master` on a later run that
morning so CI can check it again. Each run also checks for new updates.

Renovate opens lockfile maintenance on Mondays
and creates or updates routine automerge branches Tuesday through Sunday.
This keeps routine merges from immediately putting the new maintenance branch
behind `master`. Manual-review updates and vulnerability alerts remain eligible
every day. Renovate can still refresh an existing maintenance branch on a later
run so a stale lockfile PR can retry before the next Monday.

The PR gate also exercises the CI actions, their uv, Helm, and OpenTofu inputs,
and the allowlisted validation tools whose major updates are eligible for
automerge. Independent deployment and operator-tool majors each get a separate
manual-review PR so one compatibility decision can proceed while another waits.
Rendering and offline checks leave deployed workloads, provider plans, and
operator procedures outside their coverage. Kubernetes release-line changes,
Talos major upgrades and downgrades require review of live upgrade preconditions.
Kubernetes patches and Talos patches and minors remain eligible for automerge.
Renovate waits three days for Kubernetes releases to allow time for schema
publication. When changing the Talos release line,
review its Kubernetes ceiling against the [Talos support matrix](https://docs.siderolabs.com/talos/v1.14/getting-started/support-matrix).

Gotenberg stays within the major supported by Paperless's bundled conversion
client. The [Paperless operational note](paperless.md) records the request-field
incompatibility and the acceptance check required before lifting that limit.

The OpenTofu `required_version` constraint is manually managed. Renovate excludes
the Terraform CLI dependency it detects in the root module. It tracks the CI
OpenTofu version with a three-day delay so the installer can publish metadata.

CI reads the supported Python range from project metadata; the Taskfile's
preferred interpreter must satisfy it. Renovate leaves this range manually
managed and continues updating Python packages and their uv lock. Review the
range with Ansible core upgrades. Renovate reads the OpenTofu registry from
the provider lock. Native lock maintenance refreshes Python transitive
dependencies and maintains provider selections within their constraints.
Provider version PRs regenerate their lock hashes. Verify extraction and
artifact updates when changing these files.
The [Ansible support matrix](https://docs.ansible.com/projects/ansible-core/devel/reference_appendices/release_and_maintenance.html#ansible-core-support-matrix)
defines the upstream compatibility boundary.

## Sources

- [Repository Renovate configuration](../../../../.renovate.json)
- [Exporter PR workflow](https://github.com/edgard/iperf3_exporter/blob/master/.github/workflows/ci.yml)
- [Routesmith PR workflow](https://github.com/edgard/routesmith/blob/master/.github/workflows/ci.yml)
- [Release age](https://docs.renovatebot.com/configuration-options/#minimumreleaseage) describes timestamp support and vulnerability exceptions.
- [Custom config filenames](https://docs.renovatebot.com/self-hosted-configuration/#configfilenames) take precedence over the built-in list.
- [Renovate self-hosted settings](https://docs.renovatebot.com/self-hosted-configuration/#requireconfig) describe how the runner processes repositories without a local file.
- [CI toolchain](../../../../.github/actions/setup-toolchain/action.yml)
- [Taskfile interpreter default](../../../../Taskfile.yaml)
- [Python project metadata](../../../../pyproject.toml)
- [Python lock](../../../../uv.lock)
- [Provider lock](../../../../terraform/.terraform.lock.hcl)
- [App metadata](../../../../apps/selfhosted/renovate-operator/app.yaml)
- [Helm values](../../../../apps/selfhosted/renovate-operator/values.yaml)
- [Raw manifests](../../../../apps/selfhosted/renovate-operator/manifests)
- [Local extraction dry runs](https://docs.renovatebot.com/modules/platform/local/) explain how to check dependency discovery without creating branches.
- [Renovate rebasing](https://docs.renovatebot.com/updating-rebasing/) explains how the bot regenerates branches after the base changes.

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Talos installer contract](../../decisions/talos-image-factory.md)
- [Validation](../../architecture/validation.md)
