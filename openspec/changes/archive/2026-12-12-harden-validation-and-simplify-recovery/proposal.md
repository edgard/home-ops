# Proposal

## Why

With Python optimization enabled, the current ApplicationSet check accepted a nonexistent values file that normal Python rejected. The same mechanism protects data and alert generation, so these checks need consistent behavior before further simplification.

## What Changes

- Make operational validation independent of Python optimization, including direct calls, Task entry points and alert inventory writes.
- Simplify ApplicationSet selection checks where equivalent inputs and rejection of drift can be demonstrated without another render.
- Review storage admission by responsibility and retain only refactors that preserve recovery behavior and make decisions easier to follow.
- Assess validation cost and justify each new permanent check against native coverage and a concrete risk.
- Recheck initial admin and bootstrap credential lifecycle, a verification Restore, historical failed pods and the Ansible cryptography warning. Record evidence and safe next steps. Separate live remediation from this change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-validation` gains optimization-independent checks and evidence criteria for expanding permanent validation.

## Impact

Changes may affect validation modules, the platform storage filter, focused offline tests and operator documentation. Existing `platform-recovery` and `gitops-resource-ownership` requirements remain acceptance criteria. No changes to deployment inputs, chart count, public commands, recovery modes, warning policy, credentials or live resources are planned.
