# Proposal

## Why

Forgejo has no configured mailer for repository notifications or email address
verification. The iCloud records in `terraform/cloudflare/dns.tf` establish
neither a working mailbox nor permission to send from an address.

## What Changes

- Allow existing accounts to receive notifications and verify addresses
  through authenticated iCloud SMTP with mandatory STARTTLS on port 587.
- Give mail its own 1Password item and ExternalSecret. Keep Git available
  when mail inputs are missing and keep SMTP off outside production serving.
- Document sender approval, activation, delivery checks, rotation and rollback.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `forgejo` gains optional outbound mail while retaining private access,
  operator-controlled accounts and isolated recovery.

## Impact

Implementation affects Forgejo 17.0.5 startup, app values, ESO inventory and
operator guidance. Mail content and recipient addresses will leave the homelab
through iCloud. DNS, ingress, registration, runner access, the six enrollment
keys and existing backups require no changes.
