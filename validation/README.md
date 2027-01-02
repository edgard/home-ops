# Validation

Keep permanent validation small: native tools validate deployment configuration;
a few serial, offline pytest checks protect credentials, data, infrastructure
compatibility, and wiki links. Executable adapters and `test_*.py` files live
here together; pytest does not run Helm or contact a cluster.

| Command | Responsibility |
| --- | --- |
| `task deps` | Synchronize Python tools, Ansible collections and verified go-jsonnet |
| `task generate` / `task generate:check` | Refresh Grafana inventories / check drift and render file-backed ConfigMaps |
| `task fmt` / `task fmt:check` | Format / check YAML, Python, and Terraform |
| `task lint` | Native syntax, schema, workflow, Ansible, OpenTofu, and Kubernetes validation |
| `task lint:config` | Check Task and Renovate schemas and parse the mounted YAML and Python helper |
| `task lint:kubernetes` | Render every app, then run kubeconform, Pluto, workload input checks and data guards |
| `task test` | Run the small serial offline suite |
| `task test -- validation/test_wiki.py` | Check wiki links and app-page coverage |
| `task check` | Formatting checks, native validation, and offline tests |

Run `task deps` first. On macOS or Linux (arm64 or x86_64), `task deps:jsonnet`
installs the checksum-pinned Go CLI in the existing virtualenv. The Lint job uses
the same task. Keep the matching binary with recovery tooling. Check the pinned
version against the Argo CD release's go.mod when upgrading the repo-server.
The installer reads `VERSION` from [configmaps.py](configmaps.py). Change that
pin and all four Task checksums together. The CLI search path cannot restrict
absolute imports, so validation allows only literal text imports in the
JSON-shaped manifests and stages declared files in a private directory.
Recovery publishes verified batches atomically and refuses existing paths.

Python must satisfy the project metadata; uv never downloads
an interpreter. Native local tools are Task, uv, yamlfmt, OpenTofu, actionlint, jq,
ShellCheck, Helm, kubeconform, and Pluto. Operator tasks also need the 1Password
CLI. Offline credential checks use synthetic inputs. Kubernetes validation downloads charts and schemas. OpenTofu initializes locked
providers in a temporary directory with the backend disabled and the committed
provider lock read-only.

CI runs Format, Lint, Tests, Dependency Review and PR title and workflow
checks before Quality Gate. See [the workflow checks](https://github.com/edgard/.github/blob/master/CONTRIBUTING.md#check-workflows)
for the local commands. The
first three jobs synchronize the same Python lock. Dependency Review uses
GitHub's dependency graph. Only Lint installs go-jsonnet, Ansible collections
and Kubernetes validators.
Format also needs OpenTofu for formatting. Tests needs no operator CLI, native
Kubernetes CLI, collection installation, credentials, or live services. JUnit
results are retained even on failure; Quality Gate requires every job to succeed.

## Application selection

Before pulling charts, [discovery](sources.py) checks the root target and
Git generator, category project and namespace, server and release name.
The root must select namespaces, projects and appsets exactly once each.
Discovery checks the [ApplicationSet](../argocd/appsets/apps.appset.yaml)
with and without separate CRDs and with and without difference rules.
The CRD checkout follows the Helm skipCrds switch. The conditional
`ignoreDifferences` field must forward the full list and leave sources alone.
Discovery compares only the supported expressions. It preserves quoted
contents and rejects stray tokens even when spacing around a pipe varies.
It does not execute Go templates or predict controller reconciliation.
The values alias must select the same
repository and master revision as the app directory. Only the matching
app's values.yaml is supported. Extend the [Helm adapter](helm.py) and the
check together before adding overrides or changing the template structure.

## Workload inputs

`task generate:check` checks the assets present and the alert inventory offline.
Both generation modes require the root name and every child directory name
to be unique across namespaces. Use lowercase ASCII letters, digits and
internal hyphens. Names such as `x`, `2` and `a-b` are valid. A trailing
hyphen, as in `a-`, fails before the rules file is replaced.

The offline check cannot see a missing chart dependency. Run `task lint:kubernetes` or
`task check` for the [cross-resource checks](inputs.py). The same Lint job
blocks Quality Gate. The check joins all source types once by namespace, kind
and name after the last render. It checks Pod and standard controller templates,
including CronJobs and init containers, env, envFrom, direct and projected
volumes, item paths, static file subPaths and explicit imagePullSecrets.
Optional references may be absent. Service-account injection, credential
validity and arbitrary operator custom fields are outside this check.
Dynamic file selections fail closed. There are no approved dynamic exceptions.

For each of the six media Deployments the verifier must mount the full
boot directory at `/storage-check`, the media PVC at `/media` and its own
wave -1 script ConfigMap at `/verification`. All three mounts must be
unambiguous and read-only. Either automatic reload or explicit reload of
the verifier map is supported. Main-container mounts are independent.

The independent ExternalSecret check accepts implicit and explicit targets.
A Replace template supplies only its output keys. The Argo credential object's
creationPolicy Merge requires an existing Secret. Template mergePolicy Merge
is unsupported by handoff. Populated Secrets remain forbidden.

Exact prerequisites outside the render are the Kubernetes CA publisher's
`backup-system/kube-root-ca.crt` (ca.crt), [mirror enrollment](../docs/wiki/apps/backup-system/backup-store.md)
(dataset-guid and bucket), and [storage identity](../ansible/roles/platform/tasks/storage_identity.yml)
(pool-guid and system-disk). An unused or shadowed contract fails validation.
Other inferred Secrets require a rendered producer such as a Certificate, Talos
ServiceAccount, Redis initialization Job or Envoy certgen Job. Static checks
cannot establish that a controller has completed delivery.

## Permanent checks

- Scoped credential references, access boundaries and ignored/untracked sensitive artifacts.
- Kubelet CSR approval credentials cannot approve Kubernetes API client certificates.
- Production secret delivery, reconciliation predicates and Talos identity validation.
- Talos bootstrap installer tag and Tuppr target alignment, and interpreter alignment.
- Platform and storage recovery checks cover committed input selection, retained-data
  evidence, CSI binding identity and writable pool mounts. Empty-site preparation
  rejects foreign or retained storage and only resumes matching pending claims.
- Backup coverage checks match completed uploads to the source PVC and backup run,
  track missed or partial runs and check enrolled workstation sources. The
  [Velero enrollment check](test_backup_coverage.py) compares both schedules
  with the runtime namespace list, recovery fence and B2 descriptor identity.
  Rendered schedules must retain DataUploads and select the OpenEBS snapshot class.
- CRD schema conversion, wiki local links, and app-page coverage.
- Raw/rendered populated Secrets; app-template PVC rollout replicas/strategy;
  shared-media group/ownership policy; Paperless GPT persistence, complete OCR,
  original PDFs, existing metadata, and shared data ownership.

The serial Kubernetes adapter owns a temporary workspace, private Helm homes,
and a small explicit environment. It pulls each distinct chart once per run,
renders all apps with their production release names and namespaces, checks that every appdata claim is covered by the Velero policy, includes CRDs, exports served schemas, then runs native
validators. It has bounded subprocesses/retries and cleans up on success or
failure. CRD conversion and schema precedence retain their existing behavior;
kubeconform skips CRD definitions in raw and rendered manifests.

Failures identify the app/tool/resource without echoing manifests, rejected
values, or parser excerpts. HTTP status codes can be reported for downloads.
For a detailed native diagnostic, reproduce locally with synthetic/nonsecret
inputs; do not publish raw configuration payloads in CI logs.

## Development cycle

Use explicit input errors in operational Python. Optimization removes
`assert` statements, including those in modules called from Task. Keep
assertions in tests. Exercise changed guards with normal Python and
`-OO` in fresh interpreters. Check invalid inputs fail before writes,
valid output is unchanged and command errors omit input payloads.

When extending permanent validation, describe the failure in the PR and
show why native tools and existing checks miss it. Compare physical lines in
`validation/*.py` (excluding `test_*.py` and `conftest.py`), distinct Helm
pulls and release renders before and after with the same inventory and tool
versions. Report added dependencies and any effect on offline checks.
Explain growth separately from simplifications. Use the existing render
and avoid duplicating a check with the same coverage. Preserve independent
checks that protect recovery and credential delivery on separate paths.

Use extensive change-specific testing during implementation when useful. Before
merge, remove temporary tests and fixtures and summarize commands/results in the
PR. Keep a permanent test only for one of the concrete risks above, with minimal
deterministic code that native validation does not already cover. No blanket
requirement for a lasting test per behavior change, coverage quota, simulation
framework, disabled legacy suite, policy inventory, or tests of the runner/toolchain.

Ordinary startup, probes, model/temperature settings, and app API compatibility
do not become permanent tests by being called compatibility checks. Existing
Renovate limits and runtime safeguards remain in their owning configuration.
Lifecycle, restore/rollback, transport, and installer simulations are removed.
Changes to those operations need targeted implementation verification and review;
the permanent suite does not prove a live restore, bootstrap, or application.

The test profile verifies the VictoriaMetrics tools archive and runner for
the version pinned in the deployed image. CI checks the named MetricsQL
cases in JUnit and rejects missing or skipped cases. For equivalent local
coverage set `VMALERT_TOOL` to the matching executable. Without it these
scenarios skip locally. The Helm adapter in [helm.py](helm.py) uses the
same isolated environment and tool budget as the Kubernetes checks.
