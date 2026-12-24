# Terraform and external infrastructure

Purpose: locate Cloudflare, Tailscale, provider secrets, and state boundaries.
Status: current. Reviewed against: `19061c03` and this revision.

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
It preserves the provider lock file, remote B2 state and `errored.tfstate`.
If a write fails, check for that private recovery file in the project
directory. Secure a copy and compare its lineage, serial and resources with
the latest backend state before reconciling and planning again. Keep state
contents out of Git, logs and tickets.

The root module pins the Cloudflare provider version. The DNS module declares
the provider source. When reviewing a provider upgrade, check `task tf:plan`
for unexpected writes to unchanged records, as seen in the earlier
[DNS refresh regression](https://github.com/cloudflare/terraform-provider-cloudflare/issues/7396).

## Cloudflare Zero Trust bootstrap

The [organization](../../../terraform/cloudflare/zero-trust.tf) is account-wide,
optional and independent of Luna. To stage only the organization, supply this
root input in the operator configuration (replace the account ID):

```hcl
zero_trust = {
  account_id = "<account ID>"
}
```

The [root input](../../../terraform/main.tf) defaults `team_name` to `edgard`
(`edgard.cloudflareaccess.com`). A plan does not reserve the name. If Cloudflare
reports a conflict, stop and agree on an override before applying again.

Use a provider credential with Access organization write permission, not
billing write permission. Review `task tf:plan`: the only new resource should
be `module.cloudflare.cloudflare_zero_trust_organization.homelab[0]`.
If the account already has an organization, import that address using the
account ID and match its existing team domain before any apply. Never replace
an existing organization to onboard Luna. Keep the input on subsequent runs;
`prevent_destroy` guards against accidental removal, not team domain changes.

Creating the organization does not confirm Free plan enrollment. OpenTofu
does not purchase or change subscriptions. If Cloudflare requests billing
onboarding, stop and follow [Cloudflare's setup guide](https://developers.cloudflare.com/cloudflare-one/setup/)
for the Free plan only. It describes payment details even for Free. If that
step creates the organization, import it rather than creating it twice.

## Optional Luna configuration

The [machine API resources](../../../terraform/cloudflare/luna.tf) are absent
even with the organization configured. Before enabling them, confirm free account entitlements,
no competing Access applications or records, and an unused, dedicated remotely
managed tunnel without private routes. The configuration replaces its ingress
rules. Create the tunnel and a separate expiring service token outside OpenTofu;
never pass credential values or fetch tunnel credentials through a data source.

Add `luna` inside `zero_trust` with `tunnel_id` and `service_token_id`
(resource UUID, not client ID). Keep these identifiers consistent across
plans and applies: omitting `luna` after staging requests destruction of
its resources, not the shared organization. Review the plan before every apply. DNS requires a second explicit
`publish_dns` opt-in. Keep it false until the [connector prerequisites](../apps/machine-api/luna-tunnel.md)
are satisfied. The application uses Service Auth on the entire hostname; the
tunnel validates the application audience. The origin must independently enforce
identity and operations. No other API inherits this grant.

## Sources

- [Terraform secret references](../../../ansible/roles/cli_secrets/files/terraform.env)
- [Maintenance runbook](../operations/secrets-maintenance.md)
- [Terraform root module](../../../terraform/main.tf)
- [Provider lock](../../../terraform/.terraform.lock.hcl)
- [Renovate update rules](../../../.renovaterc.json5)
- [Cloudflare provider source](../../../terraform/cloudflare/main.tf) and [DNS records](../../../terraform/cloudflare/dns.tf)
- [Tailscale resources](../../../terraform/tailscale.tf)
- [Scoped native commands](../../../ansible/roles/cli_secrets/files/scoped.py)
- [CLI tasks](../../../Taskfile.yaml)

## Related pages

- [Networking](networking.md)
- [Secrets](secrets.md)
- [Validation](validation.md)
