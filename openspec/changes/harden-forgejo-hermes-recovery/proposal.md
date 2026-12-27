# Harden Forgejo and Hermes recovery
## Why
A successful capture can conceal missing application state. Recovery can also release writers or automation before storage, identity and isolation checks finish.
## What Changes
- Verify Hermes content and offsite evidence, monitor source age and private Webapp access, and protect existing client configuration.
- Gate Forgejo enrollment, startup, cold handoff and restored access on independently verified evidence.
- Close disk publication races, restrict launcher access and isolate retained guest automation.
## Capabilities
### New Capabilities
None.
### Modified Capabilities
- `hermes-workstation` adds export acceptance, restore evidence and renewal safeguards.
- `alert-coverage` adds verified freshness and private route checks.
- `forgejo` adds database, enrollment and recovery release checks.
- `platform-recovery` adds committed hold enforcement and disk lifecycle checks.
## Impact
Guest and platform Ansible roles, backup jobs and tooling, monitoring, admission policies, Forgejo images and recovery runbooks change together. Existing approval rules and backup credential filtering stay unchanged.
