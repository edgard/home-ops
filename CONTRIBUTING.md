# Contributing to Home Ops

## Report a problem or suggest a change

Search [existing issues](https://github.com/edgard/home-ops/issues) first. Use the
[bug report or feature request form](https://github.com/edgard/home-ops/issues/new/choose)
for public feedback. For a suspected vulnerability, follow the
[security policy](SECURITY.md) and report it privately.

Follow the [code of conduct](CODE_OF_CONDUCT.md) in project discussions.

## Open a pull request

Use a [Conventional Commit](https://www.conventionalcommits.org/) title such as
`fix(api): handle missing inputs` or `docs: explain setup`. The title becomes the
squash commit subject. Choose `build`, `chore`, `ci`, `docs`, `feat`, `fix`, `perf`,
`refactor`, `revert`, `style` or `test`. A scope is optional. Put `!` before
the colon for a breaking change. CI checks the title again after edits.

Work on a branch based on `master`. Keep the change focused, explain why
it helps and link any related issue. Open the PR against `master`. In the PR
template, record what you tested and any checks you could not run.

Before merging, bring the branch up to date, resolve review conversations
and wait for the [required `Quality Gate`](.github/workflows/ci.yml) to pass.

Name the affected app, manifest or OpenTofu resource. Describe any deployment, data or
rollback implications. Argo CD can apply merged changes automatically.

## Get started

Start with the [wiki index](docs/wiki/index.md) and read the
[repository rules](AGENTS.md). Use the [local setup guide](docs/wiki/agent-workflow.md#local-setup)
to install the tools and run `task deps`. Keep temporary files outside the checkout.

## Check your change

Run `task fmt`, review the diff, then run `task check` before committing.
For wiki changes, also run `task test -- validation/test_wiki.py`.
The [validation guide](validation/README.md#development-cycle) explains focused
checks and when to keep a permanent test.

Update affected [wiki pages](docs/wiki/AGENTS.md) in the same PR and list the
pages you reviewed. Explain how to verify infrastructure changes without
requiring access to the live cluster. Flag any storage or recovery impact.

## Check workflows

Run `actionlint -shellcheck shellcheck` and
`zizmor --offline --min-severity medium .github` from the repository root.
Quality Gate requires both checks. The [PR workflow](.github/workflows/ci.yml)
pins the tool images by digest.
