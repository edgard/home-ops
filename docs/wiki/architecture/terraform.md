# Terraform and external infrastructure

Purpose: locate external infrastructure, provider credentials and shared state.
Status: current. Reviewed against: `989c5641` and this revision.

OpenTofu manages Cloudflare DNS, Tailscale and selected public GitHub repositories
in the same S3-compatible B2 state. Argo CD and platform bootstrap own Kubernetes
resources. `task tf:plan` and `task tf:apply` use `op run` for backend,
Cloudflare and Tailscale credentials from the 1Password Homelab vault.
Both GitHub providers use the signed-in GitHub CLI. Check `gh auth status`
and confirm the active account has admin access to the managed repositories.
Use OpenTofu 1.11 or newer. The [scoped command](../../../ansible/roles/cli_secrets/files/scoped.py)
passes the CLI token to the REST provider through a sensitive
[ephemeral variable](../../../terraform/variables.tf) for plan and apply.
OpenTofu omits that variable from saved plans and state.
Credential variables are sensitive. The
root module accepts the zone ID as a nonsensitive input and marks it sensitive
when passing it to the Cloudflare module. OpenTofu masks sensitive attributes
in its output. State, plans and crash logs can still contain credential values.
Keep them outside Git and protect the B2 state versions when restoring a backup.
After rotating an operator credential, run `task tf:plan` and review any
unexpected changes before applying. Both tasks initialize the committed provider
lock read-only, validate, and use the default OpenTofu workspace. `tf:apply`
builds a new plan for that invocation and applies it without a prompt when
changes exist. Its private temporary plan is removed on exit.

## GitHub ownership

The [explicit inventory](../../../terraform/github/repositories.tf) owns
repository settings, topics, default branches, secret scanning, push
protection and the existing Pages site. The `homepage` entry sets GitHub's
website link to [www.edgard.org](https://www.edgard.org). Keep it aligned
with the separately managed Pages custom domain.
The module also manages the declared
[rulesets](../../../terraform/github/rulesets.tf), [Actions permissions and
Dependabot settings](../../../terraform/github/settings.tf), and
[deployment environments and branch policies](../../../terraform/github/deployments.tf).
Workflows, secret values, app installations and settings outside these
resources remain independently managed.

OpenTofu manages the [common and project-specific issue labels](../../../terraform/github/labels.tf)
individually. Project labels include accessibility in the shared repository,
manual review in home-ops and the exporter's dependency and Release Please
labels. Preserve the existing repository, name, color and description when
adopting a label. Import existing labels into
`module.github.github_issue_label.common["repository:name"]` or
`module.github.github_issue_label.project["repository:name"]` using
`repository:name` as the import ID. Only the first colon separates the
repository and name. Verify an empty plan before changing metadata.
The lifecycle rules protect managed labels from deletion.

The public [shared repository](https://github.com/edgard/.github) follows the
same repository, label, Actions and default branch policies. It supplies
[default community files](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/creating-a-default-community-health-file)
for repositories without a local override, including private repositories.
The five projects inherit the [contribution guide](https://github.com/edgard/.github/blob/master/CONTRIBUTING.md),
code of conduct, [security policy](https://github.com/edgard/.github/blob/master/SECURITY.md), [PR template](https://github.com/edgard/.github/blob/master/.github/pull_request_template.md) and
[issue forms](https://github.com/edgard/.github/tree/master/.github/ISSUE_TEMPLATE). Keep project instructions
and a direct private reporting link in each README. A local form or
configuration replaces the whole shared issue chooser. Keep blank issues
available and create `bug` and `enhancement` labels in each repository
before using the forms. The shared chooser points to the reporting guide
so reports go to the affected project. Licenses stay in each source tree.

The [default branch ruleset](../../../terraform/github/rulesets.tf) applies
to every repository in the inventory, including administrators. It blocks
deletion and force pushes and requires linear history. Changes go through
an up-to-date pull request with all review conversations resolved. No
approving review is required. Only squash merges are allowed, with the PR
title and an empty commit body by default. Auto-merge is available per PR.

The same ruleset requires CodeQL results. It blocks new security findings
rated high or critical and other findings rated as errors. Before applying
this rule, enable GitHub default setup, verify default-branch
analyses and check that a PR reports CodeQL results for each repository.
Refresh older PR branches so that they run the new checks. See
[GitHub’s merge protection guidance](https://docs.github.com/en/code-security/concepts/code-scanning/merge-protection)
for how GitHub evaluates findings in changed lines.

Before adding a repository, verify that GitHub Actions reports a single
`Quality Gate` check on every pull request. Each repository lists its own prerequisites
and calls the shared gate action, as in the [home-ops workflow](../../../.github/workflows/ci.yml).
Keep this job name stable. If the base branch advances, update the PR
branch and wait for the new check before merging.

The homepage `github-pages`, Routesmith `desktop-release` and iperf3_exporter
`release-please` environments accept deployments only from their repository's
default branch. All three block administrator bypass. Keep the Pages source and the
[Routesmith release workflow](https://github.com/edgard/routesmith/blob/master/.github/workflows/release.yml)
in sync with that branch if it changes.

Keep the exporter's `RELEASE_PLEASE_TOKEN` only in its protected environment,
outside OpenTofu. Rotate it there and verify the Release Please job on
the default branch. A repository copy would expose it to other workflows.

The [release tag ruleset](../../../terraform/github/rulesets.tf) lets
Routesmith and iperf3_exporter create version tags such as `v1.2.3`,
`1.2.3` and `v1.2.3-rc.1`, then blocks updates and deletion. Publish a
new version to correct a release.

Enable [immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)
in GitHub separately from the OpenTofu tag rules. The setting protects
future publications. Existing releases retain their original status.
The [policy checks](../../../terraform/github/policies.tf) stop a plan when
either release repository has immutability disabled. Restore the setting in
GitHub before proceeding. The check uses the same inventory as tag protection.
Verify it with `gh api repos/edgard/REPO/immutable-releases --jq .enabled`,
substituting the repository name.

[Routesmith](https://github.com/edgard/routesmith/blob/master/docs/release.md#review-and-publish)
requires manual review of its installers, checksum manifest and signature bundle. For the
[exporter](https://github.com/edgard/iperf3_exporter/blob/master/.github/workflows/release.yml),
deploy the draft workflow before enabling immutability. It must verify the
two archives and checksum file before publication. Keep the setting enabled
when rolling forward. A workflow that uploads after publication would leave
an incomplete release that cannot be repaired in place.

Both projects install the same pinned [Cosign CLI](https://github.com/edgard/.github/blob/master/.github/actions/setup-cosign/action.yml)
for signing and verification. Each project defines its own trusted workflow
identity and publication checks. Both release workflows use the pinned
[attestation action](https://github.com/edgard/.github/blob/master/.github/actions/attest-release/action.yml)
for build provenance and the source dependency SBOM. The exporter also signs
the GHCR index by digest before promotion. Verify new publications using the
[desktop instructions](https://github.com/edgard/routesmith/blob/master/docs/release.md)
or the [exporter instructions](https://github.com/edgard/iperf3_exporter#installation).
A successful Release Please run alone does not establish that assets were published.

Pin actions to full commit SHAs before adding a repository. The default
`GITHUB_TOKEN` is read-only and cannot create or approve pull requests.
Declare write permissions on the jobs that publish releases or upload scans.
Automation that opens PRs needs a separate credential. Dependabot alerts
are enabled while automatic security update PRs stay off. GitHub generates
the [dependency graph when alerts are enabled](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-alerts).

The [additional policies](../../../terraform/github/policies.tf) keep
Actions logs and artifacts for 90 days by default. Review changes from
external forks before approving their workflow runs, including repeat
contributors. This approval lets CI run and is separate from PR review.
See [GitHub's Actions permissions API](https://docs.github.com/en/rest/actions/permissions)
for the two settings.

The [repository resource](../../../terraform/github/repositories.tf) manages
secret scanning and push protection. Keep generic secret patterns outside
OpenTofu until GitHub supports them for this inventory. During adoption
the [non-provider patterns API](https://github.blog/changelog/2024-07-23-enable-secret-scanning-for-non-provider-patterns-on-repositories-with-the-rest-api/)
returned HTTP 200 but left the setting disabled. Verify the returned status
and a fresh read before adding it. [Validity checks](https://docs.github.com/en/code-security/concepts/secret-security/validity-checks)
remain off because they send detected credentials to issuers.

All six public repositories use [GitHub CodeQL default setup](https://docs.github.com/en/code-security/concepts/code-scanning/setup-types).
The [OpenTofu check](../../../terraform/github/policies.tf) reads each repository's
setup and requires the following languages. GitHub may add languages or aliases.

| Repository | Required analyses |
|---|---|
| .github | Actions |
| dotfiles, home-ops, homepage | Actions, JavaScript/TypeScript, Python |
| iperf3_exporter | Actions, Go, Python |
| routesmith | Actions, Python, Rust, Swift |

When adding a repository, enable default setup in GitHub and include it in
`codeql_languages`. Wait for the initial scan to finish before checking the
plan. Verify [actual scan results](validation.md#code-scanning) on the default
branch and a pull request before relying on merge protection.

OpenTofu checks private reporting on each repository. If the check fails,
restore private reporting in GitHub so the security policy links work.

When onboarding an existing repository, import both Actions settings with
the [provider's JSON import IDs](https://github.com/magodo/terraform-provider-restful/blob/v0.26.0/docs/resources/resource.md#import-id).
Use the endpoint path for both `id` and `path`. In `body`, select only the
managed fields (`days` or `approval_policy`) with null values. To retire a
setting, use a [removed block](https://opentofu.org/docs/language/resources/syntax/)
with `destroy = false` and verify the plan only forgets that binding.

For an existing repository, import its resources before applying policy changes.
Check the full plan for imports only, then verify an empty plan. The repository
resource blocks destruction while its lifecycle rule is present. Use an up-to-date
checkout before applying. An older checkout missing the module can plan deletions
against the shared state. Check live rules after ruleset edits because the
provider does not model every GitHub review option.

`task lint:terraform` initializes providers in a temporary directory with the
backend disabled and validates against the committed root lock. Provider
checksums cover macOS ARM64 and Linux AMD64. Provider changes update their
declarations and lock together, using the OpenTofu registry.

`task tf:clean` runs locally without 1Password. In `TERRAFORM_DIR` (the
repository's `terraform/` directory by default), it removes `.terraform/`
and top-level, nonhidden files matching `*.tfplan` or `terraform.tfstate*`.
It preserves the provider lock file, remote B2 state and `errored.tfstate`.
If a write fails, check for that private recovery file in the project
directory. Secure a copy and compare its lineage, serial and resources with
the latest backend state before reconciling and planning again. Keep state
contents out of Git, logs and tickets.

The root module pins the Cloudflare provider version. The DNS module declares
the provider source. When reviewing a provider upgrade, check `task tf:plan`
for unexpected writes to unchanged records, as seen in the earlier
[DNS refresh regression](https://github.com/cloudflare/terraform-provider-cloudflare/issues/7396).

## Sources

- [Terraform secret references](../../../ansible/roles/cli_secrets/files/terraform.env)
- [Maintenance runbook](../operations/secrets-maintenance.md)
- [Terraform root module](../../../terraform/main.tf)
- [GitHub module](../../../terraform/github/main.tf) and [provider authentication](https://registry.terraform.io/providers/integrations/github/latest/docs#github-cli-authentication)
- [Repository policy endpoints](../../../terraform/github/policies.tf)
- [Provider lock](../../../terraform/.terraform.lock.hcl)
- [Renovate update rules](../../../.renovate.json)
- [Cloudflare provider source](../../../terraform/cloudflare/main.tf) and [DNS records](../../../terraform/cloudflare/dns.tf)
- [Tailscale resources](../../../terraform/tailscale.tf)
- [Scoped native commands](../../../ansible/roles/cli_secrets/files/scoped.py)
- [CLI tasks](../../../Taskfile.yaml)

## Related pages

- [Networking](networking.md)
- [Secrets](secrets.md)
- [Validation](validation.md)
