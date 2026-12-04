# Split operator credentials from Talos secrets

Purpose: record which inputs belong in Git and which belong with the operator.
Status: historical. Reviewed against: `f73a66d4d60b9fd7e373eb1cfcbde4e8df270083`.

[PR #225](https://github.com/edgard/home-ops/pull/225) removed an extra
operator Vault file and restored env-backed inputs for Bitwarden and the
Terraform backend. At that snapshot, Talos bootstrap secrets remained in committed Ansible Vault.
The [unified Bitwarden/SecretSpec implementation](https://github.com/edgard/home-ops/blob/bcbbe16f31dad3a79f8213b711f990faa72e7d48/docs/wiki/architecture/secrets.md)
later superseded this split. See the [current secret architecture](../architecture/secrets.md). A page may document the
names and flow of inputs but must not copy their values.

## Sources

- [Credential split, PR #225](https://github.com/edgard/home-ops/pull/225)
- [Historical Taskfile](https://github.com/edgard/home-ops/blob/2b1488a25dc2af9e6c4d35c0960cba3306b6ec7b/Taskfile.yaml)
- [Historical Talos Vault file](https://github.com/edgard/home-ops/blob/2b1488a25dc2af9e6c4d35c0960cba3306b6ec7b/ansible/roles/talos/files/secrets.vault.yml)

## Related pages

- [Secrets](../architecture/secrets.md)
- [Talos bootstrap](../architecture/talos-bootstrap.md)
