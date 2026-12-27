## 1. Implementation

- [x] 1.1 Install guest `kubectl` and add the user-only GitOps binding.
- [x] 1.2 Implement Mac enrollment, certificate checks, safe SSH installation and renewal.
- [x] 1.3 Cover credential leakage and unrelated config preservation with focused offline tests. Verify backup exclusions.
- [x] 1.4 Update `docs/wiki/apps/workstations/hermes.md`, `docs/wiki/architecture/secrets.md` and `docs/wiki/log.md`.

## 2. Verification

- [x] 2.1 Validate OpenSpec strictly, run the wiki test, then run `task fmt` and `task check` before commit. Record wiki review in the PR.
- [x] 2.2 After merge and sync, verify the binding, provision the client and enroll from the Mac. Check guest mode, context, DNS, TLS, identity, authorization and expiry.

Initial enrollment was verified after [#715](https://github.com/edgard/home-ops/pull/715). Renewal and withdrawal remain lifecycle checks in the [workstation runbook](../../../../docs/wiki/apps/workstations/hermes.md#cluster-operations); neither was performed for this archive.

- [ ] 2.3 Verify renewal with a fresh key and certificate. On withdrawal verify denial after pruning and review outstanding certificates before regrant.
