# Forgejo Runner

Purpose: execute one trusted personal Linux job at a time with Docker and Buildx.
Status: current. Reviewed against: `9f9d77ed` and this revision.

## Commission the runner

The [values](../../../../apps/selfhosted/forgejo-runner/values.yaml) enable one
owner runner with a private Docker daemon. Use `ubuntu-latest` for Ubuntu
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
  an unchanged database, resume using the existing registration.
- **Rotation and recovery.** Hold before rotation or server maintenance.
  Revoke compromised or retired registrations. After production database
  replacement, keep the server on loopback with routes and Service withdrawn.
  Inventory eligible registrations by port forward. Remove restored managed
  identities and stop on unknown ones or uncertain history. For an intended
  runner create one fresh pair and verify delivery as above. Confirm superseded
  registrations are rejected without polling. A retired or never commissioned
  service must have no eligible runner. Keep access closed on partial delivery
  or any mismatch. Reopen Git first, review pending work, resume polling last
  and run a disposable job. An isolated drill never uses production runner
  credentials.
- **Scaling.** Measure peak node usage and Git latency under builds. The
  sidecar budget covers nested jobs with separate Docker and containerd
  limits. Workspace and cache have independent limits. For future concurrency
  add a separate registration, pod, daemon and scratch space per slot. Never
  scale replicas against one token.

## Local compatibility results

A disposable Forgejo 17.0.5 instance with Runner 13.3.0 and Docker 29.10.2
ran on ARM64 over an isolated local HTTP origin. These results cover the
pinned Ubuntu 24.04 and 26.04 tool images on that architecture. Recheck
the amd64 jobs over private HTTPS on Talos when commissioning.

| Check | Local result |
| --- | --- |
| Discovery | Push and pull request events used `.github/workflows` and checked out the expected private SHA. Adding `.forgejo/workflows` selected only that directory and the deliberate exit 9 failed the job. |
| Reusable workflow | The unchanged local `./.github/workflows/package.yml` path accepted both boolean inputs. Dependent jobs verified the returned value. The GitHub-hosted condition requires adaptation. |
| Linux matrix | Both labels passed setup-go v6, Go 1.26.1 tests, Redis service DNS and a PING query. The two jobs ran sequentially. |
| Job exchange | A local composite action, GitHub checkout v7.0.1 and cache v4.3.0 worked. A second single-job process restored the saved key and compared the exact contents with the artifact downloaded using Forgejo v3 actions. |
| Replacement | Docker loss stopped polling. A new daemon session passed cleanup. The server rejected the revoked runner, accepted the replacement, then the two matrix jobs demonstrated a cold miss and an exact-key hit. |
| Containers | Docker build and Buildx with the docker-container driver and `--load` both produced runnable images. The following job found none of the deliberately abandoned images, network, volume or container. |
| Networking | The job could not reach a synthetic HTTP service on the Docker host's published loopback port. Attaching both containers to a private bridge and requesting `http://probe:9579/health` succeeded. Repeat with the actual amd64 exporter before migration. |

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
