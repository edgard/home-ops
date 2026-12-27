## Why

Hermes needs recurring administrative access to the homelab from the guest.
A dedicated username lets the operator identify and withdraw its grant
independently of the Mac administrator.

## What Changes

- Make `cluster-admin` the approved default for enrolled Hermes. Install
  guest `kubectl` and reconcile the user binding through GitOps.
- Enroll and renew separately from the Mac with a dedicated client certificate.
  Keep operator credentials on the Mac and exclude guest credentials from backups.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `hermes-workstation` gains cluster administration and a credential lifecycle.

## Impact

Changes affect the Hermes application, guest provisioning and operator workflow.
Compromise of the workstation can compromise the cluster and its Secrets.
Pod permissions and operator-only 1Password workflows remain unchanged.
