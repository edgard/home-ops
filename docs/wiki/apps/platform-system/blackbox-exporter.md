# Blackbox Exporter

Purpose: probe application routes, public DNS resolvers and IPv4 internet targets from inside the cluster.
Status: current. Reviewed against: `39b5ae71` and this revision.

VictoriaMetrics sends the target and probe module to the private service. The storage probe uses the readiness Service so Kubernetes withdraws its endpoint when pool, SMART or maintenance checks fail. The exporter is stateless.

The [Hermes target](../../../../apps/platform-system/victoria-metrics/config/scrape.yaml)
uses `hermes_401` for an anonymous GET through private DNS and the HTTPS
Gateway. It verifies the certificate and hostname and accepts only a direct
401 from `/api/sessions`. A 200, redirect (even to a 401) or TLS failure
fails the probe. Do not send a session cookie or access token.
During a [maintenance hold](../../architecture/uptime.md#hermes-workstation)
probing continues so operators can inspect the route before release.

## Sources

- [Application](../../../../apps/platform-system/blackbox-exporter/app.yaml)
- [Helm values](../../../../apps/platform-system/blackbox-exporter/values.yaml)

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
