"""Prevent data loss or incomplete application recovery at first handoff."""

import subprocess

import pytest
from ansible.errors import AnsibleFilterError


def test_manual_recovery_requires_retained_checksum(module_loader):
    storage = module_loader("platform/filter_plugins/storage.py")
    record = {
        "namespace": "selfhosted",
        "name": "paperless",
        "uid": "f75ad2e5-0023-4a7e-8132-49fe8c8e68cf",
        "dataset_guid": "121",
        "snapshot": "verified",
        "snapshot_guid": "122",
        "verification": "retained-checksum",
    }
    proof = {"pool_guid": "120", "claims": [record]}
    assert storage.recovery_claims(proof, "120") == [record]
    for method in ("unverified", "native-postgresql"):
        record["verification"] = method
        with pytest.raises(AnsibleFilterError, match="Manual evidence requires"):
            storage.recovery_claims(proof, "120")


def test_direct_pool_writer_must_stop_before_restore(module_loader):
    storage = module_loader("platform/filter_plugins/storage.py")
    mount = {"name": "shared", "mountPath": "/files"}
    pod = {
        "kind": "Pod",
        "metadata": {"name": "writer", "namespace": "another-namespace"},
        "spec": {
            "containers": [{"volumeMounts": [mount]}],
            "volumes": [
                {"name": "shared", "hostPath": {"path": "/var/mnt/dpool/dump"}}
            ],
        },
    }
    inventory = [{"api_found": True, "item": {"kind": "Pod"}, "resources": [pod]}]
    assert storage.recovery_consumers(inventory, []) == ["Pod another-namespace/writer"]
    host = pod["spec"]["volumes"][0]["hostPath"]
    for path in ("/", "/var", "/var/mnt", "/var//mnt/dpool", "/var/mnt/dpool/data"):
        host["path"] = path
        assert storage.recovery_consumers(inventory, [])
    host["path"] = "/var/mnt/dpool-other"
    assert not storage.recovery_consumers(inventory, [])
    host["path"] = "/"
    mount["subPath"] = "var/log"
    assert not storage.recovery_consumers(inventory, [])
    mount["subPath"] = "var/mnt/dpool"
    assert storage.recovery_consumers(inventory, [])
    del mount["subPath"]
    mount["subPathExpr"] = "$(DIR)"
    assert storage.recovery_consumers(inventory, [])
    mount["readOnly"] = True
    assert storage.recovery_consumers(inventory, [])
    mount["recursiveReadOnly"] = "IfPossible"
    assert storage.recovery_consumers(inventory, [])
    mount["recursiveReadOnly"] = "Enabled"
    assert not storage.recovery_consumers(inventory, [])


def test_only_bootstrap_driver_can_propagate_host_root(module_loader):
    storage = module_loader("platform/filter_plugins/storage.py")
    mount = dict(
        name="host-root",
        mountPath="/host",
        readOnly=True,
        mountPropagation="HostToContainer",
    )
    spec = {
        "serviceAccountName": "openebs-zfs-node-sa",
        "volumes": [{"name": "host-root", "hostPath": {"path": "/"}}],
        "containers": [{"name": "openebs-zfs-plugin", "volumeMounts": [mount]}],
    }
    owner = dict(
        kind="DaemonSet", name="zfs-localpv-node", uid="driver", controller=True
    )
    driver = {
        "kind": "DaemonSet",
        "metadata": dict(name=owner["name"], namespace="kube-system", uid="driver"),
        "spec": {"template": {"spec": spec}},
    }
    pod = {
        "kind": "Pod",
        "metadata": dict(name="node", namespace="kube-system", ownerReferences=[owner]),
        "spec": spec,
    }
    inventory = [
        {"api_found": True, "item": {"kind": o["kind"]}, "resources": [o]}
        for o in (driver, pod)
    ]
    assert not storage.recovery_consumers(inventory, [])
    owner["uid"] = "other"
    assert storage.recovery_consumers(inventory, []) == ["Pod kube-system/node"]
    mount["readOnly"] = False
    assert len(storage.recovery_consumers(inventory, [])) == 2


def test_rebound_csi_handle_is_the_data_identity(module_loader):
    storage = module_loader("platform/filter_plugins/storage.py")
    uid = "f75ad2e5-0023-4a7e-8132-49fe8c8e68cf"
    handle = "pvc-5ddf6f0f-d422-44ae-8850-6a93d98477a4"
    source = {
        "namespace": "selfhosted",
        "name": "atuin",
        "uid": uid,
        "handle": handle,
        "dataset_guid": "123",
        "snapshot_guid": "124",
        "snapshot": "restored",
        "verification": "retained-checksum",
    }
    proof = {"pool_guid": "120", "claims": [source]}
    assert storage.recovery_claims(proof, "120") == [source]
    source["handle"] = "../dpool/other"
    with pytest.raises(
        AnsibleFilterError, match="Invalid or duplicate recovery identity"
    ):
        storage.recovery_claims(proof, "120")


def test_platform_inputs_stay_at_captured_commit(module_loader, tmp_path):
    sources = module_loader("platform/files/sources.py")
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True)

    git("init", "--quiet")
    files = (
        "apps/system/sample/values.yaml",
        "apps/system/sample/manifests/extra.yml",
        "argocd/root.app.yaml",
    )
    for name in files:
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("committed")
    git("add", ".")
    git(
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.org",
        "-c",
        "commit.gpgSign=false",
        "commit",
        "--quiet",
        "-m",
        "sources",
    )
    (repo / files[0]).write_text("staged edit")
    git("add", files[0])
    (repo / files[1]).write_text("unstaged edit")
    extra = "apps/system/sample/manifests/local.yaml"
    (repo / extra).write_text("untracked")
    dest = tmp_path / "export"
    dest.mkdir()
    result = sources.export_sources(repo, dest)
    assert result["revision"] == git("rev-parse", "HEAD").strip()
    assert set(result["paths"]) == set(files)
    assert all((dest / name).read_text() == "committed" for name in files)
    assert not (dest / extra).exists()


def test_pending_preparation_requires_its_original_owner_and_inputs(module_loader):
    storage = module_loader("platform/filter_plugins/storage.py")
    spec = {
        "storageClassName": "zfs-appdata",
        "accessModes": ["ReadWriteOnce"],
        "resources": {"requests": {"storage": "1Gi"}},
    }
    claim = {
        "metadata": {
            "uid": "f75ad2e5-0023-4a7e-8132-49fe8c8e68cf",
            "namespace": "selfhosted",
            "name": "atuin",
            "annotations": {"home-ops.edgard.org/recovery-claim": "our-cluster"},
        },
        "spec": dict(spec),
        "status": {"phase": "Pending"},
    }
    storage.require_prepared_claim(claim, spec, "our-cluster")
    with pytest.raises(AnsibleFilterError):
        storage.require_prepared_claim(claim, spec, "another-cluster")
    claim["spec"]["dataSourceRef"] = {"kind": "VolumeSnapshot", "name": "prior"}
    with pytest.raises(AnsibleFilterError):
        storage.require_prepared_claim(claim, spec, "our-cluster")


def test_retained_appdata_cannot_enter_empty_site_preparation(module_loader):
    storage = module_loader("platform/filter_plugins/storage.py")
    pvs = {"old": {"spec": {"storageClassName": "zfs-appdata"}}}
    with pytest.raises(AnsibleFilterError, match="unaccounted"):
        storage.require_empty_site_inventory(pvs, {}, {"dpool/k8s"}, {}, {})
    with pytest.raises(AnsibleFilterError, match="unaccounted"):
        storage.require_empty_site_inventory(
            {}, {}, {"dpool/k8s", "dpool/k8s/old"}, {}, {}
        )


def test_recovery_includes_raw_claims_and_rejects_ambiguous_sources(
    module_loader, tmp_path
):
    import yaml

    claims = module_loader("platform/files/claims.py")
    manifests = tmp_path / "apps/media/example/manifests"
    manifests.mkdir(parents=True)
    pvc = {
        "kind": "PersistentVolumeClaim",
        "metadata": {"name": "data", "namespace": "media"},
        "spec": {"accessModes": ["ReadWriteOnce"]},
    }
    path = manifests / "claim.yaml"
    path.write_text(yaml.safe_dump(pvc))
    assert (
        claims.render_claims(tmp_path)[0]["spec"]["storageClassName"] == "zfs-appdata"
    )
    (manifests / "duplicate.yml").write_text(path.read_text())
    with pytest.raises(ValueError, match="duplicate"):
        claims.render_claims(tmp_path)
    for k, v in (
        ("storageClassName", ""),
        ("dataSourceRef", {"name": "old"}),
        ("volumeName", "old"),
        ("selector", {"matchLabels": {"a": "b"}}),
        ("volumeMode", "Block"),
    ):
        invalid = pvc | {"spec": pvc["spec"] | {k: v}}
        with pytest.raises(ValueError, match="binding"):
            list(claims.managed_claims([invalid]))


@pytest.mark.parametrize("name", ["hermes-root", "hermes-projects"])
def test_workstation_storage_cannot_self_admit(module_loader, name):
    claims = module_loader("platform/files/claims.py")
    storage = module_loader("platform/filter_plugins/storage.py")
    size, path = claims.WORKSTATION[name]
    key = f"workstations/{name}"
    meta = {
        "name": name,
        "namespace": "workstations",
        "uid": "fa0a4a8d-4c98-4a58-a1ba-a6267789c834",
    }
    spec = claims.workstation_claim(name)
    pvc = {"kind": "PersistentVolumeClaim", "metadata": meta, "spec": spec}
    assert not list(claims.managed_claims([pvc]))
    with pytest.raises(ValueError):
        list(claims.managed_claims([pvc | {"metadata": meta | {"namespace": "media"}}]))
    for wrong in (
        {"storageClassName": "zfs-appdata"},
        {"resources": {}},
        {"dataSource": {"name": "old"}},
    ):
        with pytest.raises(ValueError):
            list(claims.managed_claims([pvc | {"spec": spec | wrong}]))

    def check(claims, volumes, *, cold=True, halted=False):
        storage.workstation_bindings(claims, volumes, cold=cold, halted=halted)

    check({}, {})
    check({key: pvc | {"status": {"phase": "Pending"}}}, {})
    affinity = {
        "key": "kubernetes.io/hostname",
        "operator": "In",
        "values": ["homelab"],
    }
    pv_spec = {
        "claimRef": meta,
        "capacity": {"storage": size},
        "local": {"path": path},
        "nodeAffinity": {
            "required": {"nodeSelectorTerms": [{"matchExpressions": [affinity]}]}
        },
        "persistentVolumeReclaimPolicy": "Retain",
        "accessModes": ["ReadWriteOnce"],
    }
    bound = {"status": {"phase": "Bound"}}
    pv = bound | {"metadata": {"name": name}, "spec": pv_spec}
    current = {key: pvc | bound}
    check(current, {name: pv}, cold=False)
    check(current, {name: pv}, halted=True)
    with pytest.raises(AnsibleFilterError, match="Halted"):
        check(current, {name: pv})
    with pytest.raises(AnsibleFilterError, match="Orphan"):
        check({}, {name: {"spec": {}}}, halted=True)
    for wrong in (
        {"local": {"path": "/var"}},
        {"capacity": {"storage": "1Gi"}},
        {"claimRef": meta | {"uid": "old"}},
    ):
        with pytest.raises(AnsibleFilterError):
            check(current, {name: pv | {"spec": pv_spec | wrong}}, halted=True)


def test_missing_claims_block_handoff_before_binding_lookup(module_loader, repo_root):
    import yaml

    storage = module_loader("platform/filter_plugins/storage.py")
    storage_class = (
        repo_root
        / "apps/kube-system/zfs-localpv/manifests/zfs-localpv-appdata.storageclass.yaml"
    )
    resources = {
        "Namespace": [{"metadata": {"uid": "cluster"}}],
        "StorageClass": [yaml.safe_load(storage_class.read_text())],
        "PersistentVolumeClaim": [],
        "PersistentVolume": [],
        "ZFSVolume": [],
    }
    inventory = [
        {"item": {"kind": kind}, "resources": rows, "api_found": True}
        for kind, rows in resources.items()
    ]
    desired = [{"metadata": {"namespace": "app", "name": "data"}}]
    for mode, missing in (
        ("existing", "app/data, media/media"),
        ("empty", "app/data, media/media"),
        ("prepare", "media/media"),
    ):
        with pytest.raises(
            AnsibleFilterError, match=f"^Missing required PVCs: {missing}$"
        ):
            storage.storage_bindings(
                desired, inventory, "dpool/k8s\tfilesystem\t12", [], mode
            )
