# Tasks

## 1. Confirm prerequisites and confinement

- [x] 1.1 Recheck controller images, served CRDs, route matching, policy targets, TLS and log controls against live schemas and server-side dry runs; record supported features and gaps in the PR.
- [x] 1.2 Verify the installed Open Parcels release, scopes, HTTPS and anonymous denial against the pinned API contract; if absent, verify that production stays unbound and use only a temporary stub outside the checkout.
- [x] 1.3 Verify the fixed HTTPS origin, catch-all rejection, absence of private routing and hardened cloudflared pod in rendered configuration. Keep Flannel unchanged and document residual process egress risk.
- [x] 1.4 Update `docs/wiki/architecture/networking.md` and review `docs/wiki/architecture/talos-bootstrap.md` against the actual boundary; verify that no existing listener, route or firewall opening changes.

## 2. Edge configuration and credential delivery

- [x] 2.0 Add optional OpenTofu Zero Trust organization bootstrap; verify an organization-only synthetic plan has no subscription, tunnel, application or Luna DNS changes.
- [ ] 2.1 Check Cloudflare entitlements and locked provider state behavior. Add disabled-by-default OpenTofu configuration for proxied DNS, Service Auth, fixed HTTPS tunnel origin and rejecting fallback. Validate and review a sanitized plan for unintended changes, costs or secret persistence.
- [ ] 2.2 Add separate ExternalSecret mappings and scoped delivery checks. Verify only the intended consumer can read each secret, rotation reloads it and missing values fail closed without printing values.
- [ ] 2.3 Document independent issuance, handoff, rotation, emergency denial and rollback in `docs/wiki/architecture/terraform.md`, `docs/wiki/architecture/secrets.md` and `docs/wiki/operations/secrets-maintenance.md`; verify the procedure needs no Luna vault access or plaintext prompts.

## 3. Dedicated GitOps gateway

- [ ] 3.1 Render a dedicated Argo CD application, namespace, restricted connector, Gateway, ClusterIP proxy and certificate. Compare existing ingress renders and verify certificate trust, workload permissions and rejection of unauthorized attachments.
- [ ] 3.2 Add origin JWT and identity checks, exact GET/POST routes, full rewrites, verified upstream TLS, independent local limits and metadata-only logs. Verify controller conditions and fail-closed behavior with absent or invalid policies before publishing.
- [ ] 3.3 Add the corresponding wiki app pages and review `docs/wiki/architecture/gitops-delivery.md`, `docs/wiki/architecture/uptime.md`, index, sources and log. Check controller ownership, recovery defaults, monitoring and source links with `task test -- validation/test_wiki.py`.

## 4. Parcel adapter

- [ ] 4.1 Implement fixed-upstream requests with server-side read/write authentication and filtered responses. Verify with a stub that no caller headers, redirects, additional fields or sensitive errors cross the boundary.
- [ ] 4.2 Implement bounded pagination, archived lookup, duplicate checks and strict POST validation. Exercise successful creation, concurrent duplicates, partial results, timeouts, oversized bodies and invalid fields against the stub; assert upstream call counts.
- [ ] 4.3 Document Luna's exact URL, headers, body, responses and retry behavior on the relevant app page. Verify examples with synthetic data against the stub, never a live write without explicit approval.

## 5. End-to-end verification and review

- [ ] 5.1 Exercise authorized reads and stub writes plus missing, invalid, revoked and wrong-audience credentials. Verify independent revocation, expired assertions, bad TLS, direct-origin denial, unknown hosts, ambiguous paths, unsupported methods and queries using stub counters.
- [ ] 5.2 Verify independent 429 responses, no marker leakage across logs, emergency shutdown, restoration to deny-all and unchanged internal ingress. Record sanitized evidence and remove all temporary fixtures and test grants.
- [ ] 5.3 Verify operator-controlled destination-bound credential injection and a scheduled Luna stub request. If unavailable, record the blocker, keep production off and do not claim a successful scheduled test.
- [ ] 5.4 Run strict OpenSpec validation, `task fmt` and `task check` before committing. Inspect the diff and working tree including ignored artifacts. Open a branch PR with architecture, threat model, deployment and rollback, Luna contract, Wiki review, test evidence and unmet activation gates.

## Workflow follow-up

- Require separate production approval after all gates pass. Confirm an authorized read and negative probes after activation. No live test parcel without explicit permission.
