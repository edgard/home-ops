# KubeVirt

Purpose: KubeVirt runs guest VMs on the cluster as first-class Kubernetes
workloads, with the Containerized Data Importer (CDI) importing guest disk
images into cluster storage.
Status: current. Reviewed against: `01a7f6ab` and this revision.

## Deployment

The app at `apps/platform-system/kubevirt/` is manifest-only: the upstream
release manifests for KubeVirt v1.10.0 (operator and KubeVirt CR) and CDI
v1.67.0 (operator and CDI CR) are vendored unmodified, byte-for-byte.
`manifests/checksums.sha256` records the pinned release checksums,
`validation/test_vendored_manifests.py` enforces them, and the repository
formatting and lint gates exclude the directory so the vendored bytes are
never rewritten. The custom resources keep their upstream defaults.
The release manifests create the `kubevirt` and `cdi` namespaces, and both are
destinations of the `platform-system` AppProject; the Application itself
deploys to `platform-system`.

This is the first app without a chart. The apps ApplicationSet emits a Helm
chart source only when an `app.yaml` declares a `chart:`, so chartless apps
receive only the repository source and their `manifests/` directory.

## Data and recovery

Guest disks are CDI DataVolumes on `zfs-appdata`, landing as ZFS filesystems
under `dpool/k8s`. The `velero-appdata-policy` volume policies match on storage
class and bound phase rather than namespace, so guest disks are covered by
Velero backups with `velero-zfs` snapshots automatically; prefer a stopped
guest for consistent snapshots. Base images are imported once from a pinned
URL with a sha256 checksum; a checksum mismatch fails the DataVolume instead
of importing corrupt data.

## Networking and monitoring

Guests attach to the default pod network. Exposure follows the repository
pattern: a Service targeting the guest, published through an HTTPRoute on the
existing wildcard Gateway with TLS terminated there and internal DNS published
to UniFi. No metrics scraping is configured for the platform yet; operator
health is tracked through pod status and the KubeVirt and CDI resource status.

## Operational note

Upgrades are separate changes: bump both pinned release sets in Git, apply with
guests stopped where possible, and never let an upgrade ride along with
unrelated work. Renovate does not track the raw release YAML, so bumps are
manual. From `manifests/`, `shasum -a 256 -c checksums.sha256` verifies the
vendored bytes against the pinned release checksums.

Inspect the platform with:

```sh
kubectl --context admin@homelab get crd | rg -i 'kubevirt|cdi'
kubectl --context admin@homelab -n kubevirt get kubevirts,kubevirt-operator,pods
kubectl --context admin@homelab -n cdi get cdis,cdi-operator,pods
```

## Sources

- [App metadata](../../../../apps/platform-system/kubevirt/app.yaml)
- [KubeVirt operator](../../../../apps/platform-system/kubevirt/manifests/kubevirt-operator.yaml) and [KubeVirt CR](../../../../apps/platform-system/kubevirt/manifests/kubevirt-cr.yaml)
- [CDI operator](../../../../apps/platform-system/kubevirt/manifests/cdi-operator.yaml) and [CDI CR](../../../../apps/platform-system/kubevirt/manifests/cdi-cr.yaml)
- Upstream releases: [KubeVirt v1.10.0](https://github.com/kubevirt/kubevirt/releases/tag/v1.10.0) and [CDI v1.67.0](https://github.com/kubevirt/containerized-data-importer/releases/tag/v1.67.0)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Backup and recovery](../../architecture/backup-recovery.md)