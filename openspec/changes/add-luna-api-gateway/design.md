# Design

## Context

The existing `platform-system/gateway` accepts wildcard hosts across namespaces. Reuse its controller, not its listeners. Discovery found Envoy Gateway v1.10.1, Envoy v1.40.2, Gateway API v1.6.1, cert-manager v1.22.0 and Flannel without an identified policy enforcer. Installed v1alpha1 SecurityPolicy and BackendTrafficPolicy expose JWT and local limits; schema presence does not prove enforcement. No Open Parcels workload was identified.

Luna can send both Access headers over HTTPS. A VPN and custom authenticated MCP connector are not available. No secure unattended secret injection has been demonstrated. The [upstream project](https://github.com/open-parcels/open-parcels) already supports shipping-mail parsing; evaluate that separately if mail import alone meets the need.

## Goals / Non-Goals

**Goals:** Make each grant a client, audience, host, method, exact path and fixed upstream. Fail closed even during partial reconciliation.

**Non-Goals:** No generic proxy, credential broker, new ingress controller, mailbox access, cluster-wide CNI change or implicit permission for other APIs.

## Decisions

```text
Luna --> Cloudflare Access --> outbound-only Tunnel --> isolated cloudflared
                                                         |
                                                  verified HTTPS
                                                         v
Open Parcels <-- fixed HTTPS <-- parcel adapter <-- dedicated Envoy Gateway
```

1. Manage DNS, Access and tunnel configuration via `terraform/cloudflare` after checking the locked provider and free entitlements. Default deny the whole hostname; use a Service Auth policy scoped to the approved application with explicit token identities, no interactive Allow or Bypass. Disable caching. Configure one fixed HTTPS origin with explicit SNI and Host, terminal rejection and no private routing. Do not rely on edge path matching for authorization.
2. Use a separate Argo CD namespace, ClusterIP data plane, exact HTTPS listener, same-namespace attachment and dedicated cert-manager certificate. Restrict resource ownership to trusted GitOps writers. Attach SecurityPolicy at the gateway: validate `Cf-Access-Jwt-Assertion` signature via verified issuer JWKS, issuer, expiration, audience and approved service identity. Verify actual signed service-token claims with synthetic credentials; do not trust unsigned identity headers. Bind future grants to separate audiences and identities. Reject duplicate assertions. Require verified TLS to each upstream, including the adapter; use authenticated caller isolation at every hop. Never forward client credentials or cookies upstream.
3. Require demonstrable default-deny network enforcement before starting a connector. Prefer a separately reviewed Flannel-compatible enforcer; otherwise stop for an isolated connector design review. A NetworkPolicy object alone is insufficient. Constrain DNS and Cloudflare egress, restrict origin ingress to the connector and adapter ingress to Envoy, and restrict adapter egress to the fixed backend and required DNS. Account for node-local, IPv6 and service address paths. No host networking, mounted service account tokens or management listeners reachable by the connector. Allow only necessary controller, certificate and JWKS dependencies for their respective workloads.
4. Use separate exact method/path HTTPRoutes, a full-path rewrite and per-route local BackendTrafficPolicy limits. Start with one proxy replica, GET 30/minute and POST 5/minute; limits are per replica and reset on restart. Verify raw ambiguous paths are rejected before normalization, including at the edge; block activation if unsupported. Log only route identifier, status, duration and a generated request ID. Disable request dumps, body tracing and sensitive error details throughout.
5. Prefer a constrained adapter over static header injection. It alone receives the dedicated `read` + `write` token, never `admin`. Require backend authentication enabled and verify anonymous denial. Pin and recheck the deployed release against [upstream OpenAPI](https://github.com/open-parcels/open-parcels/blob/a88be2a1842a3f8dd89f2549d123d9bbe1d31318/docs/openapi.json). Reject redirects, caller queries, override headers, duplicate JSON keys, control characters and unknown fields. Construct fresh requests. Follow bounded `X-Next-Offset` pagination internally with `include_archived=true`; fail closed on inconsistent or incomplete results. Serialize adapter creates and recheck before POST. Never automatically retry ambiguous writes; reread first. External writers can still race without upstream uniqueness guarantees.

### Luna contract and handoff

Use `GET https://api.edgard.org/openparcels/api/v1/parcels` without a body or query. Compare the returned JSON array of tracking numbers before POST to the same URL with `Content-Type: application/json`, e.g. `{"tracking_number":"EXAMPLE123","direction":"receiving","label":"Example"}`. See the [contract](specs/machine-api-access/spec.md) for validation. Return a sanitized creation result, not the upstream record. Send `CF-Access-Client-Id` and `CF-Access-Client-Secret` on every request, never follow redirects, and verify HTTPS.

Operator creates expiring per-client tokens outside Git and secret-bearing OpenTofu outputs. Keep tunnel and backend secrets in separate 1Password items delivered through scoped ExternalSecrets. Inspect provider state behavior before provisioning; avoid secret-generating resources that persist values in plans or state. Luna receives no vault access. Require operator-controlled provisioning into a verified private injector bound to the exact destination, inaccessible to model text, shell history and arbitrary commands. Browser login, chat, memory, files and task prompts do not qualify. If unavailable, leave production disabled. Prove unattended use against a stub with short-lived test credentials, then revoke them.

## Risks / Trade-offs

- Malicious email or stolen client credential: constrain operations and response data, limit volume, revoke the token and remove its origin grant. Test cached assertion lifetime and emergency denial.
- Compromised connector: network isolation limits lateral movement but it can observe transit credentials. Treat Cloudflare and connector as trusted for request confidentiality; rotate exposed credentials after compromise.
- Policy drift or missing CRDs: require Accepted, Programmed, ResolvedRefs and policy attachment checks plus negative probes before publication. Keep the adapter independently restrictive.
- Provider logs may capture URLs outside application control. Verify redaction and retention before enabling traffic; never place secrets or parcel numbers in URLs.

## Migration Plan

1. Verify prerequisites, review plans and obtain approval before any paid resource or infrastructure change outside scope. Stage isolated resources without public DNS or a production backend binding.
2. Validate through a separately gated stub with fake data and credentials. Remove test grants and fixtures. Do not write live parcels without explicit approval.
3. Only after all gates pass and activation is approved, bind the authenticated backend, confirm denial first, enable the approved client and verify a read. No other routes are published.
4. Roll back by denying Access and origin grants first, stopping the tunnel and removing public DNS. Revoke affected credentials, revert GitOps and OpenTofu changes and verify external denial and unchanged internal routes. Preserve backend data and isolation until exposure is removed.
