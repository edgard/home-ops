# Home Ops knowledge wiki

This wiki connects the repository's configuration, policies, operational
procedures, and decision history. For a repository question, start here, follow
the relevant pages, and verify their claims against the linked current sources.
The [source catalog](sources.md) maps the broader evidence, and the
[wiki rules](AGENTS.md) describe maintenance. Current manifests and tasks
remain authoritative; verify the running system separately.

## Workflows and operations

- [Agent and contributor workflow](agent-workflow.md) — change, validation, and repository conventions.
- [Velero and Kopia recovery](operations/velero-recovery.md) — application, cluster and offsite recovery.
- [Secrets maintenance and recovery](operations/secrets-maintenance.md) — provisioning, scoped commands, rotation, and recovery.
- [Paperless AI configuration and recovery](operations/paperless-ai.md) — enrichment, import routing, canaries, and index validation.
- [Wiki log](log.md) — substantial ingests and revisions.

## Architecture

- [GitOps delivery](architecture/gitops-delivery.md) — bootstrap, ApplicationSet, and reconciliation.
- [Talos and platform bootstrap](architecture/talos-bootstrap.md) — node and foundational services.
- [Networking and ingress](architecture/networking.md) — Gateway, DNS, Tailscale, and Multus.
- [Secrets and credentials](architecture/secrets.md) — 1Password, External Secrets, and scoped CLI inputs.
- [Storage and shared media](architecture/storage.md) — OpenEBS appdata, shared ZFS filesystems and workstation disks.
- [Backup and recovery](architecture/backup-recovery.md) — Kubernetes volumes, workstation snapshots and the B2 mirror.
- [Uptime monitoring](architecture/uptime.md) — Grafana dashboards, alerts and probe checks.
- [Terraform](architecture/terraform.md) — Cloudflare, Tailscale, and backend.
- [Validation and PR gate](architecture/validation.md) — native checks, pytest, and CI.

## Decisions

- [Shared media ownership](decisions/shared-media-group.md)
- [Gatus transition](decisions/gatus-transition.md)
- [Jellyfin cutover](decisions/jellyfin-cutover.md)
- [Talos Image Factory installer](decisions/talos-image-factory.md)
- [Validation architecture](decisions/validation-architecture.md)
- [Gluetun health](decisions/gluetun-health.md)

## Applications

The app pages describe dependencies and unusual behavior. Read the linked
`app.yaml`, `values.yaml`, and manifests for current settings.

### Argo CD

- [Argo CD](apps/argocd/argocd.md)

### Backup system

- [Backup store and B2 mirror](apps/backup-system/backup-store.md) · [Manual mirror](apps/backup-system/backup-store.md#run-a-manual-mirror)
- [Velero](apps/backup-system/velero.md)
- [Backup checks and workstation maintenance](apps/backup-system/backup-checks.md) · [Verify the offsite generation](apps/backup-system/backup-checks.md#confirm-the-offsite-generation)

### Home automation

- [Home Assistant](apps/home-automation/homeassistant.md)
- [Scrypted](apps/home-automation/scrypted.md)

### Kubernetes system

- [CoreDNS](apps/kube-system/coredns.md)
- [k8s-gateway](apps/kube-system/k8s-gateway.md)
- [k8tz](apps/kube-system/k8tz.md)
- [Kubelet CSR approver](apps/kube-system/kubelet-csr-approver.md)
- [metrics-server](apps/kube-system/metrics-server.md)
- [Multus](apps/kube-system/multus.md)
- [OpenEBS ZFS LocalPV](apps/kube-system/zfs-localpv.md)
- [Storage maintenance](apps/kube-system/storage-maintenance.md)

### KubeVirt

- [KubeVirt](apps/kubevirt/kubevirt.md)

### Media

- [Bazarr](apps/media/bazarr.md)
- [CrossWatch](apps/media/crosswatch.md)
- [FlareSolverr](apps/media/flaresolverr.md)
- [Jellyfin](apps/media/jellyfin.md)
- [Prowlarr](apps/media/prowlarr.md)
- [qBittorrent](apps/media/qbittorrent.md)
- [Radarr](apps/media/radarr.md)
- [Recyclarr](apps/media/recyclarr.md)
- [Sonarr](apps/media/sonarr.md)
- [Unpackerr](apps/media/unpackerr.md)

### Platform system

- [cert-manager](apps/platform-system/cert-manager.md)
- [External DNS](apps/platform-system/external-dns.md)
- [External Secrets](apps/platform-system/external-secrets.md)
- [Envoy Gateway CRDs](apps/platform-system/envoy-gateway-crds.md)
- [Blackbox Exporter](apps/platform-system/blackbox-exporter.md)
- [Grafana](apps/platform-system/grafana.md)
- [kube-state-metrics](apps/platform-system/kube-state-metrics.md)
- [Node Exporter](apps/platform-system/node-exporter.md)
- [VictoriaMetrics](apps/platform-system/victoria-metrics.md)
- [Envoy Gateway](apps/platform-system/envoy-gateway.md)
- [Reloader](apps/platform-system/reloader.md)
- [Tailscale router](apps/platform-system/tailscale-router.md)
- [Tuppr](apps/platform-system/tuppr.md)

### Self-hosted

- [Atuin](apps/selfhosted/atuin.md)
- [Bambuddy](apps/selfhosted/bambuddy.md)
- [Changedetection](apps/selfhosted/changedetection.md)
- [Doop](apps/selfhosted/doop.md)
- [Echo](apps/selfhosted/echo.md)
- [Forgejo](apps/selfhosted/forgejo.md) — private Git hosting, enrollment and recovery.
- [Forgejo Runner](apps/selfhosted/forgejo-runner.md) — trusted Linux workflows with Docker and Buildx.
- [Hindsight](apps/selfhosted/hindsight.md) — private personal memory for Hermes.
- [Karakeep](apps/selfhosted/karakeep.md)
- [Paperless](apps/selfhosted/paperless.md)
- [Renovate](apps/selfhosted/renovate-operator.md)
- [Samba](apps/selfhosted/samba.md) — guest access to shared NAS datasets on the LAN.
- [Twitch Drops Miner](apps/selfhosted/twitch-drops-miner.md)

### Workstations

- [Hermes](apps/workstations/hermes.md) · [Launcher checks](operations/hermes-launch.md) · [Guest networking and sign-in](apps/workstations/hermes.md#enroll-private-access) · [SSD backups](apps/backup-system/backup-checks.md#hermes-ssd-export)
