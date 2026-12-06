# Terraform and external infrastructure

Purpose: locate Cloudflare, Tailscale, provider secrets, and state boundaries.
Status: current. Reviewed against: `ea9268f6` and this revision.

OpenTofu manages Cloudflare DNS and Tailscale resources from this repo. Argo CD
and the platform bootstrap own Kubernetes resources. OpenTofu needs only the
Cloudflare and Tailscale providers and an S3-compatible B2 backend.
`task tf:plan` and `task tf:apply` use `op run` to supply backend credentials and provider variables
from the 1Password Homelab vault. Credential variables are sensitive. The
root module accepts the zone ID as a nonsensitive input and marks it sensitive
when passing it to the Cloudflare module. OpenTofu masks sensitive attributes
in its output. State, plans and crash logs can still contain credential values.
Keep them outside Git and protect the B2 state versions when restoring a backup.
After rotating an operator credential, run `task tf:plan` and review any
unexpected changes before applying. Both tasks initialize the committed provider
lock read-only, validate, and use the default OpenTofu workspace. `tf:apply`
builds a new plan for that invocation and applies it without a prompt when
changes exist. Its private temporary plan is removed on exit.

`task lint:terraform` initializes providers in a temporary directory with the
backend disabled and validates against the committed root lock. Provider
checksums cover macOS ARM64 and Linux AMD64. Provider changes update their
declarations and lock together, using the OpenTofu registry.

`task tf:clean` runs locally without 1Password. In `TERRAFORM_DIR` (the
repository's `terraform/` directory by default), it removes `.terraform/`
and top-level, nonhidden files matching `*.tfplan` or `terraform.tfstate*`.
It preserves the provider lock file and the remote B2 state.

The Cloudflare child module requires a provider below 5.26.0. OpenTofu checks
the root pin against that ceiling during initialization. Renovate applies the
same ceiling to proposed updates. Both guard against the
[query-parameter regression](https://github.com/cloudflare/terraform-provider-cloudflare/issues/7396)
that forces updates to unchanged DNS records. Lift both limits only after a real
zero-change plan verifies a fixed provider. DNS attributes and resource addresses
remain unchanged; no lifecycle rule suppresses DNS changes.

## Sources

- [Terraform secret references](../../../ansible/roles/cli_secrets/files/terraform.env)
- [Maintenance runbook](../operations/secrets-maintenance.md)
- [Terraform root module](../../../terraform/main.tf)
- [Provider lock](../../../terraform/.terraform.lock.hcl)
- [Dependency compatibility limits](../../../.renovaterc.json5)
- [Cloudflare module constraint](../../../terraform/cloudflare/main.tf) and [DNS records](../../../terraform/cloudflare/dns.tf)
- [Tailscale resources](../../../terraform/tailscale.tf)
- [Scoped native commands](../../../ansible/roles/cli_secrets/files/scoped.py)
- [CLI tasks](../../../Taskfile.yaml)

## Related pages

- [Networking](networking.md)
- [Secrets](secrets.md)
- [Validation](validation.md)
