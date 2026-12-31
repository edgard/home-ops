# Forgejo Runner

Purpose: execute one trusted personal Linux job at a time with Docker and Buildx.
Status: current. Reviewed against: `b10c3833` and this revision.

## Commission the runner

The [values](../../../../apps/selfhosted/forgejo-runner/values.yaml) hold the
owner runner offline during migration. Leave polling disabled while the
source is frozen. When enabled, the runner uses a private Docker daemon. Use `ubuntu-latest` for Ubuntu
26.04 or `ubuntu-24.04` for Ubuntu 24.04. Both run Linux on amd64 and share
one job slot. Push over HTTPS to a trusted private repository with Actions
enabled. Keep workflows in `.github/workflows` for GitHub discovery as well.

Only the native Docker sidecar is privileged. A job with [Docker access](https://forgejo.org/docs/latest/admin/actions/docker-access/)
can control that daemon and potentially the Talos node. Assume it can reach
the LAN and cluster. Trust must extend to service images, dependencies and
third-party actions.

For a new installation, start with `&running false` and the credential
mapping outside `manifests/`. The configuration remains available on hold.

1. Verify [private hosting and recovery](forgejo.md) first. Check actual node
   CPU, memory and ephemeral storage headroom against the requests and limits
   in the values, including simultaneous VM use. Check DNS and CA trust for
   the private Git origin, GitHub, action sources and container registries.
2. Keep Actions disabled for unreviewed repositories, including imports. Review
   every eligible workflow, event, secret, action commit and service image.
   Require [approval of external contributions](https://forgejo.org/docs/latest/user/actions/security-pull-request/).
   Prove an unrelated owner and an unapproved fork cannot run a job or obtain
   secrets before enabling normal workflows.
3. Check the owner, repository and instance runner inventories. For first
   enrollment follow the [operator procedure](../../operations/secrets-maintenance.md#forgejo-runner-credentials).
   Verify exactly one persistent user registration at
   `/user/settings/actions/runners` and match its UUID to the private record.
4. Restore and reconcile the [credential mapping](../../../../apps/selfhosted/forgejo-runner/manifests/forgejo-runner-credentials.externalsecret.yaml)
   with the runner held. Require a Ready ExternalSecret. If needed, use
   [secret refresh](../../operations/secrets-maintenance.md). Privately compare
   the delivered UUID and SHA-256 of the token with the registration record.
   Report only pass or fail. Verify only the runner container mounts the Secret.
5. Review the queue. Change `enabled: &running false` to `enabled: &running true`
   in a second PR. This includes all mounts. Confirm exactly one Ready pod,
   one online owner runner and one completed disposable job. Check Git and the
   Argo alerts for both applications. Readiness alone cannot prove a job ran.

## Operation and recovery

The [supervisor](../../../../apps/selfhosted/forgejo-runner/scripts/supervise.sh)
starts [one-job --wait](https://code.forgejo.org/forgejo/runner/src/tag/v13.3.0/internal/app/cmd/job.go)
only after verifying the private socket's pod UID and daemon session,
removing all containers, images, networks, volumes and build cache, then
checking the inventory and workspace again. The runner receives no service
account token, host mounts or Git storage. Its home, temporary files and
Docker client state start empty. Only the separate Actions cache can persist
across jobs. The [sidecar](../../../../apps/selfhosted/forgejo-runner/scripts/dind.sh)
changes the socket path on each start and blocks inbound cache traffic on
the pod uplink. No runner Service is needed. Treat every pod replacement as
a cold cache. There is no runner PVC to restore.

- **Troubleshooting.** Inspect pod events, current and previous runner logs,
  Docker logs and free node storage. The runner exits on failed cleanup or a
  session change. Kubernetes retries with backoff. Check private HTTPS,
  registration and the queue if fetching fails. If errors persist, hold the
  runner, fix the cause and replace the pod. Never bypass identity checks,
  point cleanup at another socket or prune the node.
- **Maintenance.** Stop new work and drain or cancel queued and active jobs.
  Merge `&running false` while keeping the descriptor, config and commissioned
  ExternalSecret. Verify two reconciliations with no pod or poller and working
  Git. Use this hold for planned replacements, including script changes. With
  an unchanged database, resume using the existing registration. Compare
  the new pod UID with the one recorded before the hold. Expect a cold
  cache even for previously saved keys. Require a disposable job and a
  second job that restores the new cache entry.
- **Rotation.** Hold before rotation or server maintenance. Revoke compromised
  or retired registrations. Follow the [credential procedure](../../operations/secrets-maintenance.md#forgejo-runner-credentials)
  to verify the replacement pair without polling. An isolated drill never
  uses production runner credentials.
- **Scaling.** Measure peak node usage and Git latency under builds. The
  sidecar budget covers nested jobs with separate Docker and containerd
  limits. Workspace and cache have independent limits. For future concurrency
  add a separate registration, pod, daemon and scratch space per slot. Never
  scale replicas against one token.

### Recover after database replacement

1. For a live restore, cold restore or rollback, keep polling disabled. Before
   [cold handoff](../../architecture/gitops-delivery.md#forgejo-during-cold-recovery)
   merge both holds and confirm every poller, including any outside the cluster,
   is stopped. A runner needs no claim. Preserve the commissioned mapping and
   the independent registration history.
2. Before starting restored code, prove outbound traffic is blocked. Keep the
   Service, both routes and mail off. Verify [server data and identity](../../operations/velero-recovery.md#resume-forgejo)
   on loopback. Compare accounts, sessions, tokens, SSH and deploy keys,
   integrations, hooks and all eligible runner registrations with independent
   pre-loss records and subsequent revocations. Stop on unknown access, missing
   records or an uncertain fence.
3. Revoke obsolete access again and verify rejection. Remove restored managed
   registrations. For a commissioned runner, create one fresh owner registration,
   verify the delivered UUID and token together and confirm that only the fresh
   pair succeeds without polling. A retired or never commissioned runner
   must have no eligible registration. Keep access closed on any mismatch.
4. Review hooks, pending deliveries and queued or interrupted jobs. Cancel or
   quarantine unsafe work before allowing outbound effects or reopening routes.
   Restore Git first and verify HTTPS and SSH. Keep mail off through initial
   release. Recheck the queue, then **resume the commissioned runner last**
   in a separate PR. Confirm one online runner and one completed disposable job.

## Local compatibility results

A disposable Forgejo 17.0.5 instance with Runner 13.3.0 and Docker 29.10.2
ran on ARM64 over an isolated local HTTP origin. These results cover the
pinned Ubuntu 24.04 and 26.04 tool images on that architecture. The
Talos checks below cover a subset on amd64.

| Check | Local result |
| --- | --- |
| Discovery | Push and pull request events used `.github/workflows` and checked out the expected private SHA. Adding `.forgejo/workflows` selected only that directory and the deliberate exit 9 failed the job. |
| Reusable workflow | The unchanged local `./.github/workflows/package.yml` path accepted both boolean inputs. Dependent jobs verified the returned value. The GitHub-hosted condition requires adaptation. |
| Linux matrix | Both labels passed setup-go v6, Go 1.26.1 tests, Redis service DNS and a PING query. The two jobs ran sequentially. |
| Job exchange | A local composite action, GitHub checkout v7.0.1 and cache v4.3.0 worked. A second single-job process restored the saved key and compared the exact contents with the artifact downloaded using Forgejo v3 actions. |
| Replacement | Docker loss stopped polling. A new daemon session passed cleanup. The server rejected the revoked runner, accepted the replacement, then the two matrix jobs demonstrated a cold miss and an exact-key hit. |
| Containers | Docker build and Buildx with the docker-container driver and `--load` both produced runnable images. The following job found none of the deliberately abandoned images, network, volume or container. |
| Networking | The job could not reach a synthetic HTTP service on the Docker host's published loopback port. Attaching both containers to a private bridge and requesting `http://probe:9579/health` succeeded. See the [amd64 check](#kubernetes-checks-on-amd64) for the actual exporter. |

## Kubernetes checks on amd64

The [activated runner](https://github.com/edgard/home-ops/pull/676) ran
private HTTPS push workflows from `.github/workflows` on 2026-12-26. Keep
the private run links, revisions and image digests with the operator record.
These results cover Forgejo 17.0.5 and Runner 13.3.0.

- **Checkout and builds.** [Checkout v7.0.1](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1)
  checked out the pushed SHA on Ubuntu 26.04 and 24.04. A Docker action,
  Docker 29.10.2, Buildx 0.39.1 with the docker-container driver and
  `--load`, and Compose 5.8.1 service DNS worked. Both built images ran and
  returned the expected contents. An intentional container exit 17 failed
  the job and skipped the next step.
- **Queue and cleanup.** A second push to the same workflow and branch
  cancelled the earlier run. Use separate branches and workflows to test
  queueing. On separate branches the second job waited for the first. Its first step
  found no leftover workspace marker, container, image, builder, volume
  or network. Separate checks passed after cancellation and failure.
- **Capacity.** Across 75 samples during commissioning, the pod
  reached 1.016 cores and 193 MiB working set. Kubernetes reported up to
  2,648 MiB ephemeral usage. Direct checks during the build saw 2,600 MiB
  in containerd and 1,871 MiB in Docker storage. All private Git
  `ls-remote` probes succeeded within 151 ms. These small builds sampled
  cold image pulls and cleanup. Measure again with real workloads before
  increasing concurrency.
- **Exporter.** The amd64 1.4.0 image reproduced the
  [loopback probe](https://github.com/edgard/iperf3_exporter/blob/1.4.0/tests/e2e/container.sh)
  failure. A private bridge returned HTTP 200 and `OK` from
  `http://exporter:9579/health`. No port was published. The Mac could
  not connect on port 9579 at either the node or pod address. The
  upstream workflow was unchanged. For the Forgejo job, use this private
  bridge in place of `-p` and `docker port`, with `image` set to the tested
  exporter reference.

  ```sh
  docker network create check-bridge
  docker network connect check-bridge "$HOSTNAME"
  docker run -d --platform linux/amd64 --network check-bridge --name exporter "$image"
  curl -fsS --retry 5 --retry-all-errors --retry-delay 1 http://exporter:9579/health
  ```

## Recovery and job isolation results

In a disposable ARM64 setup with the shipped supervisor, a second job
waited without an assigned task while its predecessor held a checkout,
running container, image, named volume, network and Buildx builder. The
first step found no residue after success, failure, cancellation or a
runner-only crash. A deliberately inaccessible workspace kept the next
job queued through repeated cleanup failures. Correcting file access
allowed automatic cleanup and execution. A crashed job still appeared
running in Forgejo after its process died. Inspect the poller, engine and
pending tasks before retrying or replacing a runner.

An unrelated owner's push stayed unclaimed while approved jobs completed.
A non-collaborator's fork required approval and received no task. The fork
test used a limited synthetic owner to permit the fork. Production remains
private. Keep Actions disabled for unreviewed repositories.

On a disposable K3s deployment with an External Secrets test provider,
restoring a pre-rotation database revived a retired registration. The
private recovery checks rejected unknown registrations and stale or mixed
pairs, including a Ready Secret with a mismatched token. Both pre-enrollment
and pre-rotation restores needed a fresh registration. Each passed private
Git checks, queue review and one job. A retired installation resumed Git
without any eligible runner. A separate isolated copy left the source
claim, keys, runner registration and delivered credentials unchanged.

## Held replacement and private registry

During the [runner hold](https://github.com/edgard/home-ops/pull/681),
two reconciliations left the runner absent and private Git available.
[Resumption](https://github.com/edgard/home-ops/pull/686) used the same
verified registration and a different pod UID. Both cache ports accepted
local connections. An unrelated pod with a positive control could reach
neither cache port nor either Docker TCP port. The first job after
replacement missed the old key and saved a new marker. A second job on
the other Ubuntu label restored the exact marker with
[cache v4.3.0](https://github.com/actions/cache/commit/0057852bfaa89a56745cba8c7296529d2fc39830).

Buildx pushed an amd64 image to a private owner profile before the hold.
After replacement an empty engine and fresh client configuration pulled
the image by digest and ran it with the expected output. Owner requests
for the tag, digest and layer returned 200. Anonymous requests and an
authenticated non-admin account received 401 for all three. Deleting the
test version made both manifest lookups return 404. The temporary account
was deleted and its credential stopped working.

## Platform differences

| Workflow | Result and action |
| --- | --- |
| Linux containers | Buildx produced verified linux/amd64 and linux/arm64 configurations in a single OCI archive. Follow nested indexes to the image configs. The amd64 node ran native images. Loading an arm64 image worked but running it returned an executable format error. No host binary handlers were changed. |
| Action sources | Keep the verified GitHub checkout and cache commit pins. For artifact exchange the local tests used Forgejo v3 actions. Test GitHub artifact pins independently before migrating. |
| Release automation | Keep GitHub release-please, GitHub API calls, GitHub CLI release management and GHCR publishing on GitHub until ported and authenticated for their own providers. A Forgejo repository token does not supply GitHub permissions. |
| Identity and platforms | Keep Routesmith's GitHub-hosted and GitHub OIDC issuer checks intact. Use a provider-specific trust policy for any new release flow. This runner supplies neither macOS nor Windows. |

## Compatibility record and acceptance checks

Verify each workflow on the cluster before migrating it. Use a private
disposable repository, preserving production remotes and release workflows.
For each check record server, runner, job image and tool versions, pinned
action URLs and commits, event SHA, run link, outcome and minimal required
edit. Record unchanged, adapted and unsupported cases separately. A queued,
skipped or failed check cannot count as a pass.

- **Discovery.** Start with only `.github/workflows`. Exercise push and pull
  request events, compare commit IDs, logs and final status including an
  intentional failure. Add matching `.forgejo/workflows` and require only
  [that directory](https://forgejo.org/docs/latest/user/actions/overview/) to run.
- **Ubuntu.** Both amd64 tool images are pinned in the values. Compare
  `ubuntu-latest` with the [GitHub baseline](https://github.com/actions/runner-images).
  Verify OS, arch, Git, Bash, Node, sudo, jq, tar, zstd, Docker, Buildx and
  Compose on both labels. Test pinned checkout and tool setup, a local
  composite, a Go matrix, service DNS and a database query.
- **Job exchange.** Require a cache miss then an exact-key hit with matching
  contents across processes, and a safe miss after held pod replacement.
  Verify artifact checksums in a dependent job. Use fully qualified,
  commit-pinned Forgejo [v3 or patched v4 artifact actions](https://forgejo.org/docs/latest/user/actions/advanced-features/#artifacts)
  where GitHub pins fail. [Short action names](../../../../apps/selfhosted/forgejo/config/app.ini)
  resolve on GitHub. Audit each substitution.
- **Routesmith.** With only the GitHub directory, call
  `./.github/workflows/package.yml` at job level via `workflow_call`. Test
  both `package` booleans and verify each branch and downstream
  `needs.verify.outputs.verified`. Missing or wrong outputs must fail. If
  necessary move both files to `.forgejo/workflows`, change the call path and
  record both results. The `runner.environment == 'github-hosted'` guard
  requires adaptation. Check OS, architecture and checked-out SHA for trusted
  self-hosting. Keep hosted-only release guards intact.
- **Docker.** Run a Docker action, build and run an image, then use
  `docker buildx create --driver docker-container --use` and
  `docker buildx build --load`. Inspect and run the loaded image, exercise
  Compose DNS and prove a failing container check fails the job. Record peak
  storage, CPU, memory and concurrent Git latency. Test multi-platform build
  and execution separately without changing host binary handlers.
- **Exporter.** From the job shell run the amd64 exporter with
  `-p 127.0.0.1::9579`, then request `http://$(docker port exporter 9579/tcp)/health`.
  [Published loopback](https://docs.docker.com/engine/network/port-publishing/)
  belongs to the sidecar. If unreachable, create a private user-defined bridge,
  attach the job with `docker network connect "$bridge" "$HOSTNAME"` and run the
  exporter there with `--name exporter` and no published port. Verify the
  expected response from the job at `http://exporter:9579/health` and denial
  from the LAN. Record the original result and the exact edit.
- **Packages.** Verify the owner's private profile, then push a unique Buildx
  tag with a scoped credential via `docker login --password-stdin`. Inspect
  logs for leaks. After a held replacement, use isolated clean clients to
  pull and run by digest as owner. Require denial by tag and digest for
  anonymous and authenticated unrelated users. Delete the test package,
  temporary credentials and test account.
- **Platform differences.** Review [Forgejo compatibility](https://forgejo.org/docs/latest/user/actions/github-actions/)
  for each release tool, GitHub API, token scope, permission, OIDC trust and
  GHCR login. Use provider-specific credentials or keep those steps on GitHub.
  Windows and macOS jobs require other runners.

Queue B while A leaves a checkout, network, volume, container, image and
builder. Repeat after success, failure, cancellation and a runner-only crash.
Verify B waits and sees no residue at its first step. In a disposable setup
inject failed cleanup, missing socket and a wrong UID. Require failed readiness,
no new claim and untouched foreign state. Restore the correct inputs and verify
automatic recovery. Restart only Docker during a wait and check the old poller
exits before reuse. Check termination and held replacement for overlap. Confirm
no Docker TCP listeners, including 2375 and 2376, and that cache access works
inside the job and fails from unrelated pods.

## Sources

- [Application](../../../../apps/selfhosted/forgejo-runner/app.yaml) and [pod and cache settings](../../../../apps/selfhosted/forgejo-runner/values.yaml)
- [Runner scripts](../../../../apps/selfhosted/forgejo-runner/manifests/forgejo-runner-scripts.configmap.jsonnet)
- [Secret inventory](../../../../ansible/roles/platform/tasks/secret_inventory.yml)

## Related pages

- [Forgejo](forgejo.md)
- [Secrets maintenance](../../operations/secrets-maintenance.md)
- [Velero recovery](../../operations/velero-recovery.md)
