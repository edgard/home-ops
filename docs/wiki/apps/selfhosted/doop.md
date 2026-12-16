# Doop

Purpose: run a private multiplayer design canvas with browser and MCP access.
Status: current. Reviewed against: `2846e290` and this revision.

## Access and monitoring

Use [Doop](https://doop.edgard.org) on the LAN or Tailscale. The same private
HTTPS listener carries `/ws` and streamable HTTP at `/mcp`. Approve a client
from a signed-in browser or use a revocable Doop agent key. No model account
or email service is configured. Blackbox checks the routed health endpoint.
Check a saved canvas after reload and a live MCP frame update separately.

The [private build](../../../../apps/selfhosted/doop/scripts/privacy.mjs)
closes email signup, disables link sharing and publication, requires canvas
access for frame previews and suppresses email links in logs. Keep raw upload
URLs confidential. [Upstream serves these by opaque ID](https://github.com/doop-design/doop/blob/v0.19.0/server/routes/assets.ts)
so embedded images and fonts can load in sandboxed frames. Anyone on the
private network who obtains an upload URL can retrieve that file.

## First account and secrets

Before deployment, create one Password item per [service credential](../../../../apps/selfhosted/doop/manifests/doop-credentials.externalsecret.yaml)
in Homelab. Use the mapped `doop_` names, the `workload` tag and each item's
built-in password field. Use independent random 32-byte values, hex for
the database password and signing secret, and base64 prefixed with `k1:`
for the encryption key. Keep the keys through restores. Changing the password
field alone cannot rotate an initialized PostgreSQL role.

After rollout, create a separate personal Login item for the private origin
with an email username and a generated password of at least 16 characters.
With a signed-in operator shell, set `LOGIN` to that item name and pipe the
two fields to [local enrollment](../../../../apps/selfhosted/doop/scripts/enroll.mjs).
This creates an ordinary account. It cannot reset an existing password.

```sh
op item get "${LOGIN:?}" --vault Personal --format=json |
  jq -ec '{email: (.fields[] | select(.id=="username").value),password: (.fields[] | select(.id=="password").value)}' |
  kubectl --context admin@homelab -n selfhosted exec -i deployment/doop -c app -- /app/node /etc/doop/enroll.mjs
```

## Upgrade and recovery

The [release selector](../../../../apps/selfhosted/doop/scripts/release.mjs)
pins a source revision and archive checksum. Each new Pod needs access to
GitHub and the package registry. The [build](../../../../apps/selfhosted/doop/scripts/build.sh)
uses the upstream lock and a separate production install. The Node binary
runs alongside the browser from the Puppeteer image. Review upstream runtime
requirements, Chrome discovery and each privacy change before updating.
A mismatch stops initialization. Inspect the release and build containers
before changing the pin.

PostgreSQL runs on loopback and stops after the server flushes writes.
The [claim](../../../../apps/selfhosted/doop/values.yaml) captures the database
and the application data directory in one crash-consistent CSI snapshot.
Confirm a completed DataUpload for the claim UID and a Kopia snapshot ID.
Follow the [isolated restore procedure](../../operations/velero-recovery.md#restore-one-claim-from-the-local-store)
using the Doop instance label. Start a compatible PostgreSQL major on a
writable copy, allow WAL recovery and check a known design and its uploaded
asset with the matching keys before cutover.

To withdraw the service, remove the route and set replicas to zero through
GitOps. Keep the claim and vault item. Revert to a compatible release or use
a verified pre-upgrade restore if boot migrations preclude a downgrade.

## Sources

- [Application metadata](../../../../apps/selfhosted/doop/app.yaml) and [workload settings](../../../../apps/selfhosted/doop/values.yaml)
- [Startup files](../../../../apps/selfhosted/doop/manifests/doop-config.configmap.jsonnet) and [database initialization](../../../../apps/selfhosted/doop/scripts/init.sql)
- [Upstream Dockerfile](https://github.com/doop-design/doop/blob/v0.19.0/Dockerfile) and [Compose stack](https://github.com/doop-design/doop/blob/v0.19.0/docker-compose.yml) define the production dependencies.

## Related pages

- [Secret maintenance](../../operations/secrets-maintenance.md)
- [Networking](../../architecture/networking.md)
- [Uptime](../../architecture/uptime.md)
- [Velero](../backup-system/velero.md)
