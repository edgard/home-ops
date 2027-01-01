# Contributing to Home Ops

## Report a problem or suggest a change

Search [existing issues](https://github.com/edgard/home-ops/issues) first. Use the
[bug report or feature request form](https://github.com/edgard/home-ops/issues/new/choose)
for public feedback. For a suspected vulnerability, follow the
[security policy](SECURITY.md) and report it privately.

Follow the [code of conduct](https://github.com/edgard/.github/blob/master/CODE_OF_CONDUCT.md) in project discussions.

## Open a pull request

Follow the [shared PR and title guidelines](https://github.com/edgard/.github/blob/master/CONTRIBUTING.md#open-a-pull-request).
The PR title becomes the squash commit subject. CI checks it again after edits.

Before merging, bring the branch up to date, resolve review conversations
and wait for the [required `Quality Gate`](.github/workflows/ci.yml) to pass.

Name the affected app, manifest or OpenTofu resource. Describe any deployment, data or
rollback implications. Argo CD can apply merged changes automatically.

## Get started

Start with the [wiki index](docs/wiki/index.md) and read the
[repository rules](AGENTS.md). Use the [local setup guide](docs/wiki/agent-workflow.md#local-setup)
to install the tools and run `task setup` (an alias for `task deps`). Keep temporary files outside the checkout.

## Check your change

Run `task fmt`, review the diff, then run `task check` before committing.
Use `task lint` and `task test` for focused validation.
For wiki changes, also run `task test -- validation/test_wiki.py`.
The [validation guide](validation/README.md#development-cycle) explains focused
checks and when to keep a permanent test.

Update affected [wiki pages](docs/wiki/AGENTS.md) in the same PR and list the
pages you reviewed. Explain how to verify infrastructure changes without
requiring access to the live cluster. Flag any storage or recovery impact.

## Check workflows

Follow the [shared workflow checks](https://github.com/edgard/.github/blob/master/CONTRIBUTING.md#check-workflows).
The [PR workflow](.github/workflows/ci.yml) pins the shared checks and keeps
this project’s tests and Quality Gate local.
