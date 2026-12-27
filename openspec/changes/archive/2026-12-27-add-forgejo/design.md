# Design

## Context

The [proposal](proposal.md) adds two independently reconciled applications to one amd64 Talos node. The [ApplicationSet](../../../../argocd/appsets/apps.appset.yaml) reads GitHub directly. The [Gateway](../../../../apps/platform-system/envoy-gateway/manifests/envoy-gateway.gateway.yaml) currently accepts HTTP and HTTPS. [Tailscale](../../../../terraform/tailscale.tf) routes the Gateway address and grants web access. The node runs containerd and Flannel. No separate network policy controller was evident during discovery.

## Goals / Non-Goals

Meet the [hosting](specs/forgejo/spec.md) and [workflow](specs/forgejo-actions/spec.md) requirements with one server and one concurrent job initially. Keep Git usable during runner maintenance. Preserve the option to add independent runner pods. Full GitHub API compatibility, hosted macOS and Windows jobs, untrusted builds and moving cluster bootstrap into Forgejo are outside scope.

## Decisions

### Separate server and runner

Use versioned app-template releases at `apps/selfhosted/forgejo` and `apps/selfhosted/forgejo-runner`. In normal operation give each a single Recreate Deployment, separate credentials and no mounted service account token. This follows the [existing app pattern](../../../../apps/selfhosted/atuin/values.yaml) and keeps Docker, its storage and its restarts away from the server. Reuse the existing secret store scope. Choose supported, tested release tags for the [server](https://forgejo.org/releases/), runner, Docker and job images. Keep Argo's [root repository](../../../../argocd/root.app.yaml) and existing Renovate policy unchanged.

```text
LAN / Tailscale --> Envoy 443 + 22 --> Forgejo --> one ZFS claim
                                          ^
                                          | HTTPS polling and results
                    +---------------------+---------------+
                    | Runner pod                          |
                    | Forgejo Runner --> Unix socket      |
                    |                        |            |
                    |                        v            |
                    |                 Docker sidecar      |
                    |                  |         |        |
                    |             Ubuntu job   services   |
                    +-------------------------------------+
```

### Private access and bootstrap

Use the [rootless image](https://forgejo.org/docs/latest/admin/installation/docker/#using-rootless-image) with embedded SSH. Configure the canonical HTTPS origin before routing traffic. Lock the installer, disable registration, require sign-in and default repositories to private. Use the server CLI in an operator-only bootstrap step to create the first account once. Keep the personal login outside the workload vault. Defer public key enrollment until SSH is needed. Verify the host fingerprint independently before the first SSH checkout.

Enable Git LFS explicitly. Set `DEFAULT_USER_VISIBILITY` to private and verify the actual owner's private profile before any image push, including on an existing account. [Package read access](https://forgejo.org/docs/latest/user/packages/#access-restrictions) follows the owner. Use separate clean clients for the owner, an authenticated non-admin test account without grants, and anonymous access. Verify the second account can authenticate before testing denial. Keep signups closed.

Route HTTPS through the existing listener. Use HTTPS for personal checkouts and Actions commissioning. Test owner SSH separately after key enrollment. Add a dedicated [TCP listener and TCPRoute](https://gateway.envoyproxy.io/v1.8/tasks/traffic/tcp-routing/) on the same Gateway IP, port 22 to the pod's 2222. Limit route attachment to the intended namespace and grant only the owner SSH in Tailscale. Raw TCP selects by port, so every hostname resolving to that IP reaches the same SSH server. Verify port availability, existing routes and SSH authentication. A separate LAN address would need extra DNS and routing.

### Durable state and recovery

Use [SQLite](https://forgejo.org/docs/latest/admin/setup/recommendations/) for personal traffic and one RWO `zfs-appdata` claim for the database, repositories, attachments, LFS, packages, Actions logs and artifacts, and SSH host keys. Verify all paths against the pinned image. Start with a proposed 30 GiB and short log and artifact retention. Revisit sizing after measuring actual repositories and package use. PostgreSQL would add a second service and recovery procedure for little benefit at this concurrency.

Manage the namespaced `selfhosted/forgejo` PVC as a [flat manifest](../../../../ansible/roles/platform/files/claims.py) from day one. Mount it via `existingClaim`. This keeps storage discoverable in [both Velero schedules](../../../../apps/backup-system/velero/values.yaml) even when no server Deployment is rendered. Label it `app.kubernetes.io/instance=forgejo` for selective recovery. Live CSI snapshots provide crash recovery. [Stop writers for a consistent copy](https://forgejo.org/docs/latest/admin/setup/backup/) before relying on Forgejo as the sole remote, upgrading to a new major release or importing large repositories.

### Server updates

Keep the [Renovate rules](../../../../.renovaterc.json5) and [automatic Argo sync](../../../../argocd/appsets/apps.appset.yaml) unchanged. Follow [Forgejo's upgrade guidance](https://forgejo.org/docs/latest/admin/upgrade/#backup) for the distinction between release types.

- **Patch and minor releases.** Allow the usual automated rollout after CI. Use scheduled Velero backups and missing-upload alerts. A restore can lose writes since the last usable snapshot. Record that exposure in the runbook. No operator hold precedes these updates.
- **Major releases.** Review the release notes and target tag under the existing major review policy. Keep the candidate PR unmerged. Hold the runner if commissioned, then the server. With writers stopped, require a completed Velero backup and DataUpload for this hold, source claim and snapshot, with the old release and key record identified. If verification fails, stay held or return to the unchanged release. Branch from the maintenance revision on `master` and restore the controller at the reviewed tag in a new PR with sanitized backup evidence. Check the server privately before releasing routes and polling. Retire the superseded candidate.
- **Rollbacks.** Keep normal automerge eligibility. Verify the pinned server's [database version check](https://forgejo.org/docs/latest/admin/upgrade/#unexpected-database-version) refuses an incompatible schema. Never bypass it or edit the database version. An incompatible rollback leaves the service unavailable. Return to a compatible release or use the held recovery procedure to restore matching data and keys. A Git revert alone cannot undo a migration.

### Match keys before startup

Keep each high-entropy server credential in a distinct 1Password Homelab item delivered by External Secrets. Retain the versions needed by all retained backups, including offsite copies. The [platform handoff](../../../../ansible/roles/platform/tasks/start_gitops.yml) verifies secret delivery after applying Argo. A populated value alone cannot prove it matches the database.

1. For a confirmed new installation, keep routes and runner withdrawn. An explicit one-time operation on a verified empty claim initializes Forgejo privately and records the installation ID, SSH public fingerprint and per-key fingerprints of the exact high-entropy server keys on the PVC. Include `SECRET_KEY`, required signing keys and the matching 1Password item/version identifiers. Keep the record private and retain an independent copy of the expected installation ID and fingerprints with the operator's recovery evidence outside the cluster. Never derive that reference from a candidate restore or overwrite an existing identity.
2. Snapshot the record together with the database and files. Associate the chosen Velero backup and snapshot ID with that record, server version and source claim in private recovery evidence. Preserve previous records and key versions across rotations. Update the record only after verifying a coordinated rotation on stopped data. A change to the encryption key requires a supported data migration and verified decryption.
3. On every normal start, stage the delivered keys in a pod-private memory volume. Before launching Forgejo, a read-only check compares the claim's installation ID to the independently enrolled ID supplied through External Secrets, verifies the expected database and repository store, and compares SSH and key fingerprints against the record. Use those same staged bytes for the server lifetime. A missing record, empty replacement claim or wrong nonempty key blocks startup. Log only the affected field. Do not initialize, migrate or regenerate anything on failure.
4. For recovery, verify the selected backup, actual restored binding and record offline before releasing any production writer. Keep client routes and runner withdrawn. Compare the backed-up identities against the independent record and recheck them on the real destination before resuming the server. Ordinary restores must work after drill fixtures expire.

### Isolated restore drill

Follow the [one-claim restore](../../../../docs/wiki/operations/velero-recovery.md#restore-one-claim-from-the-local-store) into a new namespace. Require the exact completed DataDownload and bound claim. Use a disposable verifier pod with no host networking, service account token, production route, runner registration or shared host mount. Supply only the matching server keys through a temporary operator-created Secret. Keep the [vault namespace allowlist](../../../../apps/platform-system/external-secrets/manifests/onepassword-store.clustersecretstore.yaml) unchanged.

Use a minimal init container with only `NET_ADMIN` and no data or secret mounts. In the [pod's network namespace](https://kubernetes.io/docs/concepts/workloads/pods/#pod-networking), install an nftables `inet` policy dropping all non-loopback input, output and forwarding for IPv4 and IPv6. Verify the rules and require a positive loopback test and denied connections to previously reachable cluster and LAN addresses by IP, DNS and an external destination. Abort before starting the restored process on any failure or inconclusive result. A namespace alone cannot provide this isolation.

Run the server and checks without capabilities on the disposable copy, using a loopback origin, disabled deliveries and no production runners. Verify SQLite including WAL, refs and Git integrity, issue and attachment contents, a fresh LFS download by checksum, SSH identity and decryption of a disposable Actions secret seeded before the drill backup. Check that secret locally without printing it or dispatching a workflow. Remove the temporary Secret, pod and identified drill storage through the retained-volume procedure. Keep the original data and independent backup intact.

### Docker execution and parallelism

Run the standard [Forgejo Runner Docker executor](https://forgejo.org/docs/latest/admin/actions/configuration/) on Kubernetes. Register it [at user scope](https://forgejo.org/docs/latest/admin/actions/registration/) after verifying the server and owner. Store its UUID and token separately from server secrets and mount only in the runner. Gate polling on daemon readiness and cleanup. Retry server unavailability with backoff. After commissioning, tolerate either Argo sync order.

Use a privileged native Docker-in-Docker sidecar. Start `dockerd` explicitly with only a shared Unix socket. The [image entrypoint](https://github.com/docker-library/docker/blob/master/dockerd-entrypoint.sh) can otherwise add a TCP listener. Match socket paths and group permissions in both containers. Configure [socket forwarding](https://forgejo.org/docs/latest/admin/actions/docker-access/) to give the job access to that daemon. Use ordinary job containers by default. Keep the runner process unprivileged. Exclude host paths, host namespaces and node sockets. BuildKit alone cannot run the images it builds. A VM would add a second platform to operate.

Set runner capacity to one and run one pod total. Two jobs on one daemon could see each other's containers, delete builders or compete for ports. For later parallelism add another pod with a distinct runner identity, one-job capacity, its own Docker sidecar and separate scratch space. Recheck node headroom under parallel load before scaling. Avoid duplicating one runner token across replicas.

### Runner registration after database recovery

A backup can predate runner setup or revive a revoked registration. Use the pre-maintenance Git revision and independent enrollment history to establish the intended runner state. Keep the owner scope and managed UUID history outside the server database. Keep tokens out of this history.

1. After replacing the production database, bind the verified server to loopback for private checks. Keep routes, the Service and polling withdrawn. Through a local port forward, inventory every registration eligible for the owner's repositories. Remove restored managed registrations. Stop on unknown identities or uncertain enrollment history.
2. If the runner was never commissioned or was retired, verify no eligible registration remains and leave it off. Otherwise create one fresh [owner registration](https://forgejo.org/docs/latest/admin/actions/registration/). Replace the UUID and token in 1Password and [refresh External Secrets](../../../../docs/wiki/operations/secrets-maintenance.md). Check both delivered fields against the same new registration without logging either value. Confirm only the new UUID is eligible and superseded IDs cannot authenticate. Keep access closed on any mismatch.
3. Review pending work before resuming polling last. Verify a single runner completes a disposable job. Routine holds and pod replacements with unchanged data reuse their registration. Isolated restore drills never change production credentials or enable a runner.

### Automatic cleanup before polling

Use a small runner supervisor and one persistent connection. Invoke [`forgejo-runner one-job --wait`](https://code.forgejo.org/forgejo/runner/src/tag/v13.3.0/internal/app/cmd/job.go) once per cycle. The supervisor owns the only polling process. This creates a point between jobs where even a queued job cannot start. A workflow exit trap can be skipped on cancellation.

- At startup, after any restart and after every job exit, stop polling. Verify the fixed shared socket and a daemon label matching the current pod UID before performing cleanup. Ignore inherited Docker contexts and never fall back to another engine.
- Remove running and stopped job and service containers, builders, images, build cache, [named and anonymous volumes](https://docs.docker.com/reference/cli/docker/volume/prune/) and non-default networks. Reset the per-job workspace, home, Docker credentials and Buildx configuration. Re-enumerate everything before invoking the next single-job process. Preserve the runner's registration and its separate bounded Actions cache directory.
- If the daemon changes during cleanup, any operation fails or the inventory is uncertain, report unhealthy and keep polling disabled. Retry from the identity check or use the runner hold for replacement. A runner-only restart must repeat the check even if the Docker sidecar stayed alive.
- Monitor the socket and daemon session while polling. On sidecar loss or replacement, stop the poller, fail any interrupted work and repeat readiness, identity and cleanup checks before polling again. On termination stop fetching immediately. Use the runner hold for planned replacements to avoid overlapping pollers.
- Bound workspace, cache, [Docker and containerd storage](https://docs.docker.com/engine/daemon/) independently. The sidecar budget includes nested builds. A clean engine costs image downloads. Confirm the Actions cache still produces a real hit across two job processes and a safe miss on pod replacement.

### Compatibility policy

Use [Forgejo workflow discovery](https://forgejo.org/docs/latest/user/actions/overview/). Review enabled workflows, actions and triggers before the first push. Keep Actions off for unreviewed imports. Resolve shorthand action references from GitHub to preserve existing upstream commit pins, with fully qualified Forgejo alternatives for incompatible actions. Audit short names before changing [the default action source](https://forgejo.org/docs/latest/admin/actions/#default-actions-url). Never substitute a different implementation silently.

| Workflow feature | Acceptance check |
| --- | --- |
| Ubuntu labels | Map `ubuntu-latest` and `ubuntu-24.04` to versioned amd64 tool images. Compare the latest image with [GitHub's current Ubuntu baseline](https://github.com/actions/runner-images). Check Git, Bash, Node, sudo, jq, tar, zstd, Docker CLI, Buildx and Compose. |
| Common checks | Exercise pinned checkout and tool setup, local composite actions, a matrix, service DNS, cache save and hit, and an artifact round trip across jobs. |
| Container releases | Run a Docker action, build, [load](https://docs.docker.com/build/exporters/), execute and push a disposable private [Forgejo image](https://forgejo.org/docs/latest/user/packages/container/). Require owner pull by digest on a clean engine and denial by tag and digest for both other clients. |
| Platform-specific features | Record required edits for GitHub API calls, release automation, token scopes, OIDC, GitHub-hosted OS images and registry credentials. Treat multi-architecture emulation as a separate compatibility check. Avoid modifying node-wide binary handlers. |

Exercise the Routesmith caller and callee pattern in a disposable Linux workflow. Start with only `.github/workflows` and call `./.github/workflows/package.yml` at job level with the boolean `package` input. Test both values and have a downstream job check `needs.verify.outputs.verified` against the expected result. Fail on missing or incorrect output. If needed, move both files to `.forgejo/workflows`, update the [local workflow call](https://forgejo.org/docs/latest/user/actions/reference/#onworkflow_call) to `./.forgejo/workflows/package.yml` and repeat. Record each result separately.

Check the hosted-runner guard separately. A Kubernetes runner cannot satisfy Routesmith's `runner.environment == 'github-hosted'` requirement. Record it as requiring adaptation even on Ubuntu. For trusted self-hosted checks, test the actual [runner OS and architecture](https://forgejo.org/docs/latest/user/actions/reference/#runner) and checked-out revision. Keep any job requiring GitHub-hosted execution on GitHub. Never spoof the environment or weaken the live release guard.

Reproduce the `iperf3_exporter` amd64 test from the job shell. Publish `127.0.0.1::9579`, read the port with `docker port` and request `/health`. [Loopback belongs to the Docker host](https://docs.docker.com/engine/network/port-publishing/), which is the sidecar's network namespace. A bridged job has a different loopback. If the original request fails, attach the job and target to a private per-job [user-defined bridge](https://docs.docker.com/engine/network/drivers/bridge/) and repeat via the container name and port 9579. Record the required workflow edit. Never count an in-container probe as a successful job-side request or widen the host binding.

## Risks / Trade-offs

- **Privileged execution.** A job with Docker control can compromise the sidecar and potentially the node. Trust includes third-party actions, dependencies and service images. Restrict execution to owner-controlled code, review pins and retain [fork approval](https://forgejo.org/docs/latest/user/actions/security-pull-request/). Do not rely on GitHub [permissions semantics](https://forgejo.org/docs/latest/user/actions/github-actions/) to limit authority.
- **Network access.** Jobs may reach the LAN and cluster. [Flannel needs policy enforcement](https://github.com/flannel-io/flannel/blob/master/Documentation/netpol.md) for NetworkPolicy rules to take effect. Verify actual reachability. Keep Docker off TCP and protect the cache endpoint from unrelated clients.
- **Shared capacity.** Limit CPU, memory, ephemeral storage and job time. Measure peak usage and Git responsiveness during a real build. Account for other planned workloads before raising concurrency.

## Migration Plan

1. Deploy hosting with enrollment locked. Verify private access, monitoring and recovery. Keep existing remotes. Enroll the runner only after the hosting checks pass. Use a disposable private repository for compatibility checks and record tested versions and necessary edits.
2. **Runner hold.** Disable new work and drain or cancel queued and active jobs. Merge a maintenance revision omitting the runner controller. Verify no polling or replacement pod after reconciliation and check Git remains usable. Revoke the identity on retirement or compromise. Routine holds preserve the registration.
3. **Server hold.** Once any commissioned runner is held, withdraw both client routes and omit the server controller and Service in Git. For each held application keep the descriptor, ExternalSecrets and chart-owned nonsecret configuration so [Helm still renders resources](../../../../validation/kubernetes.py). Keep the PVC unchanged. The [ApplicationSet](../../../../argocd/appsets/apps.appset.yaml) self-heals and prunes, and [validation](../../../../validation/data.py) requires exactly one replica for a rendered PVC workload. Verify two reconciliations, zero writers and unchanged claim UID, PV and CSI handle before a stopped-server backup or database replacement.
4. **Data recovery.** For cold recovery establish the held revision on remote master before first Argo handoff. Preserve all [storage, lock and writer checks](../../../../docs/wiki/operations/velero-recovery.md#bootstrap-a-fresh-control-plane). For a schema rollback verify a separate restore with a matching server version. Preserve the source and a rollback snapshot. Follow the [live replacement procedure](../../../../docs/wiki/operations/velero-recovery.md#restore-one-claim-from-the-local-store) under hold and verify the actual destination transfer and binding before cutover. Treat a deliberate change of binding as a separate recovery operation.
5. **Return to service.** Start the server privately and verify data through a local port forward. After database replacement, [reconcile runner registrations](#runner-registration-after-database-recovery) before opening access. Restore the normal listener bindings, Service and routes, verify Git and unrelated Gateway routes, review pending work and resume any commissioned runner last. Check GitOps health.
