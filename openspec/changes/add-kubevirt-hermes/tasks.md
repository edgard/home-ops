# Tasks

## 1. Manifest-only app support

- [x] 1.1 Extend `argocd/appsets/apps.appset.yaml` so the Helm chart source is emitted only when `app.yaml` declares a `chart:` block; verify existing child Applications render identically (dry-run diff or `argocd app diff` on sampled apps) before merging; verified via an offline helm template harness comparing old and new templatePatch output across app shapes (cluster-side diff deferred to 2.2)

## 2. KubeVirt platform

- [x] 2.1 Create `apps/platform-system/kubevirt/` (chartless `app.yaml`, `manifests/` with the official KubeVirt and CDI deployment YAMLs pinned to one release); teach repo validation about chartless apps (`sources.py` makes `values.yaml` chart-conditional, `kubernetes.py` skips the chart render), admit the `kubevirt`/`cdi` namespaces in the `platform-system` AppProject destinations, and regenerate the Grafana alert inventory; verify `task fmt`, kubeconform, and pluto pass locally (Argo CD reconciliation is verified post-merge with 2.2)
- [ ] 2.2 Confirm KubeVirt and CDI CRDs exist and the operator and CDI workloads run without restarts; verify with `kubectl get crd | rg -i 'kubevirt|cdi'` and `kubectl get pods -A | rg -i 'kubevirt|cdi'` showing no CrashLoop or non-Running pods

## 3. Platform proof (throwaway VM)

- [ ] 3.1 Create a throwaway namespace with a tiny DataVolume on `zfs-appdata` and a minimal VMI; verify the guest boots and the disk appears as a ZFS filesystem under `dpool/k8s`
- [ ] 3.2 Snapshot and delete the throwaway VM, then restore its disk from the snapshot and verify prior on-disk state survives; verify `task check` passes with the throwaway manifests removed afterwards

## 4. Secrets

- [ ] 4.1 Create one 1Password Homelab vault item per credential (`hermes_telegram_token`, `hermes_strata_api_key`), each with a concealed `value` field per the secrets convention; verify with scoped `op read` that ESO's service account can read both items
- [ ] 4.2 Add `apps/selfhosted/hermes/manifests/hermes-credentials.externalsecret.yaml` following the karakeep pattern (6h refresh, `onepassword-store`, Owner policy, remoteRefs `hermes_telegram_token/value` and `hermes_strata_api_key/value`); verify the target Secret syncs in the `selfhosted` namespace with both keys, using `task secrets:refresh` for immediate reconciliation

## 5. Hermes VM

- [ ] 5.1 Create the hermes app directory as a bjw-s `app-template` app (`app.yaml` pinning the chart at v5.4.0, like the other 31 apps) with a base-image DataVolume importing a pinned Ubuntu LTS cloud image via CDI as a `rawResource`, and extend the repo validation kubeconform skip list for `VirtualMachineInstance` and `DataVolume` (their CRDs are created dynamically by the operators, so no schema can be vendored); verify the import completes and the image DV stays Ready
- [ ] 5.2 Write the VMI `rawResource`: cloned root disk (~40 GiB, `zfs-appdata`), `spec.domain.cpu: 4`, `spec.domain.memory: 6Gi`, secret volume mounting the synced credentials; verify the VM reaches Running in the `selfhosted` namespace and the virt-launcher pod reserves the declared memory
- [ ] 5.3 Enable the `hermes gateway` Webapp in the guest (installed via cloud-init/bootstrap script, running as a service; bind `0.0.0.0`, set `webapp.public_url: https://hermes.edgard.org`, and configure a Webapp Authentication provider because the sign-in gate engages beyond loopback); verify after a guest restart the gateway is up and memories/sessions persist on the disk

## 6. Access and integration

- [ ] 6.1 Add the gateway Service (port 9120, the `webapp.port` default) and an `HTTPRoute` for `hermes.edgard.org` on the existing wildcard Gateway (TLS via the wildcard certificate; external-dns publishes to UniFi LAN DNS only); verify the Hermes Webapp loads over HTTPS and a chat session works from a LAN client
- [ ] 6.2 Verify a Telegram round-trip with the agent using only egress; verify the agent answers from the Strata endpoint and reports failures visibly when the endpoint is unreachable (test by blocking the route temporarily)

## 7. Backup coverage

- [ ] 7.1 Confirm the `velero-appdata-policy` storage-class condition captures the hermes disk claim (it matches `zfs-appdata` + Bound, so no policy change is expected); verify with a scoped or dry-run backup inclusion listing
- [ ] 7.2 Run a Velero backup including the hermes disk, restore it to a temporary claim, and verify the guest boots from the restored disk with prior state; delete the temporary restore artifacts

## 8. Wiki and delivery

- [ ] 8.1 Add wiki coverage: a virtualization architecture page, a `hermes` application page, and the manifest-only app convention in the GitOps delivery page, linked from the wiki index (the `kubevirt` application page and its index link landed with task 2.1); verify wiki-integrity checks pass (`task check`)
- [ ] 8.2 Open the PR from a feature branch with the full diff reviewed for stray artifacts; record validation evidence (readiness checks, restore test, Telegram round-trip) in the PR description