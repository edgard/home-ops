# Terraform and external infrastructure

Purpose: locate Cloudflare, Tailscale, provider secrets, and state boundaries.
Status: current. Reviewed against: `a1fd3d90` and this revision.

OpenTofu manages Cloudflare DNS and Tailscale resources from this repo. Argo CD
and the platform bootstrap own Kubernetes resources. OpenTofu needs only the
Cloudflare and Tailscale providers and an S3-compatible B2 backend. The Terraform
Task commands use `op run` to supply backend credentials and provider variables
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

The offline Terraform lint target initializes without a backend in temporary
provider data and validates with the committed root provider lock read-only.
Provider checksums cover macOS ARM64 and Linux AMD64; `tf:clean` preserves the
lock. Provider changes update their declarations and lock together, using the
OpenTofu registry. State, plans, and credentials remain ignored. A successful
lint does not constitute an applied plan.

The Cloudflare provider pin and Renovate compatibility limit avoid the
[query-parameter regression](https://github.com/cloudflare/terraform-provider-cloudflare/issues/7396)
that forces updates to unchanged DNS records. Lift the limit only after a real
zero-change plan verifies a fixed provider. DNS attributes and resource addresses
remain unchanged; no lifecycle rule suppresses DNS changes.

## Sources

- [Terraform secret references](../../../ansible/roles/cli_secrets/files/terraform.env)
- [Maintenance runbook](../operations/secrets-maintenance.md)
- [Terraform root module](../../../terraform/main.tf)
- [Provider lock](../../../terraform/.terraform.lock.hcl)
- [Dependency compatibility limits](../../../.renovaterc.json5)
- [Cloudflare module](../../../terraform/cloudflare/dns.tf)
- [Tailscale resources](../../../terraform/tailscale.tf)
- [Scoped native commands](../../../ansible/roles/cli_secrets/files/scoped.py)
- [CLI tasks](../../../Taskfile.yaml)

## Related pages

- [Networking](networking.md)
- [Secrets](secrets.md)
- [Validation](validation.md)
