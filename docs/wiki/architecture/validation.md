# Validation and PR gate

Purpose: distinguish native deployment validation, small offline checks, and live evidence.
Status: current. Reviewed against: `989c5641` and this revision.

`task check` runs formatting checks, native lint/deployment validation, and the
small serial pytest suite once. `task lint:kubernetes` renders every app and
runs kubeconform/Pluto plus data guards; `task test` remains offline and supports
normal pytest arguments. See the [validation guide](../../../validation/README.md).

[Input checks](../../../validation/sources.py) run even with optimized
Python. ApplicationSet validation distinguishes template expressions
from literal text. [Alert generation](../../../validation/alert_inventory.py)
requires one matching pair of markers for each inventory before replacing
the rules file. Follow the [review criteria](../../../validation/README.md#development-cycle)
when extending the gate.

Native formatters, yamllint, Ruff, actionlint/ShellCheck, ansible-lint, bundled
configuration schemas, and backendless OpenTofu validation retain their roles.
Python dependencies are locked. OpenTofu downloads the locked providers into
temporary storage with the backend disabled and the root lock read-only.

Kubernetes validation is a serial native-tool adapter with a private temporary
workspace and isolated Helm homes/environment. It discovers app metadata/values,
owned YAML and rendered ConfigMap manifests, and Argo CD sources, not arbitrary repository YAML. [Selection checks](../../../validation/sources.py)
check all three root sources and compare the ApplicationSet's chart, values,
directory, CRD handling, release and destination with the local render before
any chart download. The check expands the supported template branches locally
to verify that forwarding difference rules leaves source selection unchanged.
Each distinct chart is pulled once per run. Served CRD schemas precede default/catalog fallback.
Existing CRD strictness, composition, nullable/int-or-string handling, preserved
unknown fields, conflict rejection, and safe YAML loading are retained. No new
kubeconform `-strict` flag is implied. Raw and rendered validation skip only
CRD definitions.
Tool failures and unknown schemas fail the gate.
Download failures still block PRs. Diagnostics omit configuration payloads.

[Workload validation](../../../validation/inputs.py) resolves required Secret
and ConfigMap inputs across rendered apps. It checks all six independent media
verifiers even when a workload and its map disappear together. Each init
container must mount its own script, boot directory and media claim
read-only at the paths the script uses. Main-container access varies by app.
The offline
asset check alone cannot detect a missing producer. See the [coverage and
external input contracts](../../../validation/README.md#workload-inputs).

Data guards reject populated Secrets and unsafe app-template PVC rollout settings,
preserve shared-media ownership, and protect Paperless GPT persistence and
non-destructive OCR/metadata settings. One replica and Deployment Recreate do
not establish exclusive access across apps or other filesystem writers.

The offline suite covers credential scopes/artifacts, production secret/material
functions, platform compatibility relationships, schema conversion, and wiki
links/app-page coverage. It has no fake CLI/API services, worker coordination,
snapshots, mutation matrices, or tests of the test harness. Broad workload-security,
route-coverage, startup/probe, and app feature/API assertions are no longer part
of the permanent gate; configured safeguards remain in manifests and review.

The [PR workflow](../../../.github/workflows/ci.yml) runs with read-only
repository access. Checkouts leave no stored Git credentials. Lint installs Kubernetes tools
and Ansible collections. Tests performs locked Python synchronization without
collections or native/operator CLIs. Format still needs OpenTofu for formatting.
CI uploads available JUnit results after the Tests job, including on failure.
Dependency Review checks GitHub's dependency graph for newly introduced
vulnerabilities in runtime, development and unclassified dependencies.
The [title and workflow checks](https://github.com/edgard/.github/blob/master/CONTRIBUTING.md#check-workflows)
validate the proposed squash title, lint workflow syntax and embedded shell
scripts, and run offline zizmor on workflows and local actions. Medium and
high findings block the job. Editing a PR reruns the checks.
The [shared checks](https://github.com/edgard/.github/blob/master/.github/workflows/pr-checks.yml)
run against the caller's checkout without inherited secrets. They validate
the [repository policy](../../../.renovate.json) and run offline dependency
extraction. Lint checks both files mounted by the [Renovate runner](../apps/selfhosted/renovate-operator.md)
and CI validates its global configuration with the runner's image version. The local
Quality Gate job passes the results of Format, Lint, Tests and the shared
workflow to the [gate action](https://github.com/edgard/.github/blob/master/.github/actions/quality-gate/action.yml).
It runs even after failure and requires every dependency to succeed. The
[toolchain](../../../.github/actions/setup-toolchain/action.yml) uses the same
shared revision for Task setup. Update all shared pins together. A local
`task setup` runs the existing dependency installation.

## Code scanning

[GitHub CodeQL default setup](https://docs.github.com/en/code-security/concepts/code-scanning/setup-types)
analyzes Actions, JavaScript/TypeScript and Python in home-ops. GitHub runs
scans on pushes to protected or default branches, same-repository pull requests
targeting those branches, and weekly while the repository is active. The
automatic pull request trigger excludes forks. Check scan coverage before
merging an outside contribution.

The [default branch ruleset](terraform.md#github-ownership) requires CodeQL
results independently of Quality Gate. Check the latest commit in GitHub's
code scanning analyses for all three languages. Older workflow entries can
remain in Actions history. Current managed results use the
`dynamic/github-code-scanning/codeql` workflow.

## Troubleshooting validation

If Ansible Galaxy returns HTTP 5xx, the [CI toolchain](../../../.github/actions/setup-toolchain/action.yml)
installs `kubernetes.core` from the commit behind its signed upstream tag.
Ansible then checks the [original requirements](../../../ansible/requirements.yml)
offline. Missing collections, mismatched versions and other installation
errors fail Lint. When updating the collection, verify the upstream tag and
compare its packaged files with the Galaxy release before updating the
fallback commit. Local `task deps` continues to use Galaxy.

Extensive implementation verification is allowed, but temporary tests/fixtures
are removed before merge and evidence is summarized in the PR. Retain only small
checks for the enumerated risks; do not turn every implementation detail or prior
outage into a permanent contract. Runtime operator guards remain authoritative.
Removing lifecycle simulations intentionally removes ongoing bootstrap, restore,
rollback, and transport regression coverage. The offline [recovery checks](../../../validation/test_platform_recovery.py) cover
committed platform inputs, storage ownership, CSI bindings and the writer fence.
The [backup checks](../../../validation/test_backup_coverage.py) exercise backup
and workstation coverage with synthetic records. Use an actual restore drill to verify
services and data.

## Sources

- [Root contributor rules](../../../AGENTS.md)
- [Taskfile](../../../Taskfile.yaml)
- [CI workflow](../../../.github/workflows/ci.yml)
- [CI toolchain](../../../.github/actions/setup-toolchain/action.yml)
- [Validation guide](../../../validation/README.md)
- [Native Kubernetes adapter](../../../validation/kubernetes.py)
- [Data guards](../../../validation/data.py)
- [CRD schema exporter](../../../validation/schemas.py)
- [Repository checks](../../../validation/test_repository.py)
- [Wiki checks](../../../validation/test_wiki.py)
- [Python metadata](../../../pyproject.toml) and [lock](../../../uv.lock)
- [Provider lock](../../../terraform/.terraform.lock.hcl)

## Related pages

- [Validation decision](../decisions/validation-architecture.md)
- [Agent workflow](../agent-workflow.md)
- [GitOps delivery](gitops-delivery.md)

## Application assets

Keep standalone ConfigMaps in `manifests/<name>.configmap.jsonnet` with
one object per file. Use JSON syntax with literal `importstr` values
for data. Put native files under the application's `scripts/`, `config/`,
`dashboards/` or `alerting/`. A shared script belongs under its category's
`scripts/`. Stage new files before validation so imports can be checked
against tracked paths. Chart-owned configuration stays in chart values.

Run `task generate` to refresh only the two expected inventories in Grafana
rules. Run `task generate:check` for offline rendering and drift checks.
The full gate checks inventories during formatting, then renders the maps
once during Kubernetes lint. The [renderer](../../../validation/configmaps.py)
checks paths and exact payloads before native Kubernetes validation.
