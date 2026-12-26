# Terraform and external infrastructure

Purpose: locate Cloudflare, Tailscale, provider secrets, and state boundaries.
Status: current. Reviewed against: `9f9d77ed` and this revision.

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

Before applying the [Hermes](../apps/workstations/hermes.md) policy, confirm
the operator is the tailnet owner and uses untagged clients. The
[owner selector](https://tailscale.com/docs/reference/syntax/policy-file)
follows that role if ownership changes. Recheck access before any transfer.
Review the plan for the new guest tag and owner-only TCP access on ports
22 and 443. Preserve router ownership, route approvals, DNS and gateway
access. Verify both an authorized client and a denied identity after rollout.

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

## Forgejo SSH

The [tailnet ACL](../../../terraform/tailscale.tf) allows only
[`autogroup:owner`](https://tailscale.com/docs/reference/syntax/policy-file)
to reach the Gateway's SSH port over TCP. This selector follows the
tailnet Owner role. Test from an owner device off the LAN and confirm a
different tailnet user's device cannot connect. LAN traffic bypasses this
ACL. Forgejo still checks SSH keys on both paths.

For rollout, review `task tf:plan` for a single policy update with the
existing DNS, web and subnet routing rules intact. Apply through the
normal OpenTofu workflow. The [Git route](networking.md#private-git-access)
controls forwarding during maintenance. Retire the SSH rule if the port
is released or reassigned.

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
