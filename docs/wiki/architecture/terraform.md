# Terraform and external infrastructure

Purpose: locate Cloudflare, Tailscale, provider secrets, and state boundaries.
Status: current. Reviewed against: `dae123f8` and this revision.

OpenTofu manages Cloudflare DNS and Tailscale resources from this repo. Argo CD
and the platform bootstrap own Kubernetes resources. OpenTofu needs only the
Cloudflare and Tailscale providers. Its
remote S3-compatible backend remains configured in Terraform. SecretSpec supplies
backend credentials and native provider variables from the shared Bitwarden project; credential variables are
sensitive, while the zone ID is nonsensitive. Sensitivity masks display and does
not encrypt state. The root module preserves the legacy sensitivity flag on
managed zone-ID attributes, so changing secret delivery does not plan writes
solely to remove state sensitivity. The input variable remains nonsensitive.
The [migration runbook](../operations/secrets-maintenance.md)
requires a protected state backup and removal of only retired data-source entries
before a zero-change infrastructure plan. The Terraform Task commands invoke native OpenTofu through the Terraform SecretSpec scope. Both initialize and plan in the default workspace. Apply consumes that private saved plan. The commands report whether changes were found and suppress provider output that could contain credentials.

The offline Terraform lint target initializes without a backend in temporary
provider data and validates with the committed root provider lock read-only.
Provider checksums cover macOS ARM64 and Linux AMD64; `tf:clean` preserves the
lock. Provider changes update their declarations and lock together, using the
OpenTofu registry. State, plans, and credentials remain ignored. A successful
lint does not constitute an applied plan.

The Cloudflare DNS module requires a provider below 5.26.0. OpenTofu checks the
root pin against this limit during initialization. Renovate filters out releases
above the supported range. Lift both limits after a zero-change plan verifies
the upstream fix for updates to unchanged DNS records. OpenTofu continues to
track DNS attributes at their existing resource addresses. [Cloudflare provider issue](https://github.com/cloudflare/terraform-provider-cloudflare/issues/7396)

## Sources

- [CLI secret contract](../../../secretspec.toml)
- [Maintenance runbook](../operations/secrets-maintenance.md)

- [Terraform root module](../../../terraform/main.tf)
- [Provider lock](../../../terraform/.terraform.lock.hcl)
- [Cloudflare provider constraint](../../../terraform/cloudflare/main.tf)
- [Dependency compatibility limits](../../../.renovaterc.json5)
- [Cloudflare module](../../../terraform/cloudflare/dns.tf)
- [Tailscale resources](../../../terraform/tailscale.tf)
- [Scoped OpenTofu operation](../../../terraform/run.sh)
- [CLI tasks](../../../Taskfile.yaml)

## Related pages

- [Networking](networking.md)
- [Secrets](secrets.md)
- [Validation](validation.md)
