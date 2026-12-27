"""Prevent a cold handoff or destructive reset with unverifiable workstation storage."""

import json

import pytest
from ansible.errors import AnsibleFilterError


def inventory(**objects):
    return [
        {"stdout": json.dumps(dict(kind=kind + "List", metadata={}, items=items))}
        for kind, items in objects.items()
    ]


def test_cold_handoff_requires_discovery_idle_guest_and_original_lock(module_loader):
    idle = module_loader("platform/filter_plugins/workstation.py").workstation_idle
    lock = {"metadata": {"uid": "original"}}
    state = dict(Pod=[], ConfigMap=[lock])
    assert idle(inventory(**state), [], "original")
    for locks in ([], [{"metadata": {"uid": "another"}}]):
        with pytest.raises(AnsibleFilterError, match="Lost"):
            idle(inventory(**(state | {"ConfigMap": locks})), [], "original")

    crds = ["virtualmachines.kubevirt.io", "virtualmachineinstances.kubevirt.io"]
    with pytest.raises(AnsibleFilterError, match="Missing"):
        idle(inventory(**state), crds, "original")
    vm = {"metadata": {"name": "hermes"}, "spec": {"runStrategy": "Halted"}}
    state.update(VirtualMachine=[vm], VirtualMachineInstance=[])
    assert idle(inventory(**state), crds, "original")
    for change in (
        {"VirtualMachine": [vm | {"spec": {"runStrategy": "Always"}}]},
        {
            "VirtualMachine": [
                vm | {"status": {"stateChangeRequests": [{"action": "Start"}]}}
            ]
        },
        {"VirtualMachineInstance": [{"status": {"phase": "Pending"}}]},
        {"Pod": [{"status": {"phase": "Running"}}]},
    ):
        with pytest.raises(AnsibleFilterError):
            idle(inventory(**(state | change)), crds, "original")


def test_retirement_requires_clear_inventory_even_after_csi_removal(module_loader):
    idle = module_loader("platform/filter_plugins/workstation.py").workstation_idle
    state = dict(Pod=[], ConfigMap=[], PersistentVolume=[], PersistentVolumeClaim=[])
    assert idle(inventory(**state), [], None)
    with pytest.raises(AnsibleFilterError, match="Missing"):
        idle(inventory(**state), ["zfsvolumes.zfs.openebs.io"], None)
    with pytest.raises(AnsibleFilterError, match="Missing"):
        idle(inventory(Pod=[], ConfigMap=[], PersistentVolume=[]), [], None)
    for name, spec in (
        ("hermes-root", {}),
        ("hermes-projects", {}),
        ("alias", {"local": {"path": "/var/mnt/other/../hermes"}}),
        ("alias", {"hostPath": {"path": "/var/mnt/dpool/hermes-projects/volume"}}),
        ("csi", {"csi": {"driver": "zfs.csi.openebs.io"}}),
    ):
        state["PersistentVolume"] = [{"metadata": {"name": name}, "spec": spec}]
        with pytest.raises(AnsibleFilterError):
            idle(inventory(**state), [], None)


def test_ssd_writer_with_host_subpath(module_loader):
    storage = module_loader("platform/filter_plugins/storage.py")
    assert storage.overlaps_pool("/", {"subPath": "var/mnt/hermes/root"})
    assert not storage.overlaps_pool("/var/mnt/hermes-other", {})
    mount = {"readOnly": True, "recursiveReadOnly": "Enabled"}
    assert not storage.overlaps_pool("/", mount)
    for propagation in ("HostToContainer", "Bidirectional"):
        assert storage.overlaps_pool("/", dict(mount, mountPropagation=propagation))


def test_disk_hold_includes_csi_template(repo_root, module_loader, monkeypatch):
    monkeypatch.syspath_prepend(repo_root / "ansible/roles/platform/files")
    monkeypatch.setenv("HERMES_NAMESPACE", "workstations")
    monkeypatch.setenv("KUBE_CONTEXT", "offline")
    client = module_loader("platform/files/hermes.py")
    mount = dict(name="host-root", readOnly=True, mountPropagation="HostToContainer")
    spec = {
        "containers": [{}],
        "initContainers": [{"name": "verify-storage", "volumeMounts": [mount]}],
        "volumes": [{"name": "host-root", "hostPath": {"path": "/"}}],
    }
    driver = {
        "kind": "DaemonSet",
        "metadata": {"namespace": "kube-system", "name": "zfs-localpv-node"},
        "spec": {"template": {"spec": spec}},
    }
    monkeypatch.setattr(client, "get", lambda *_: {"items": [driver]})
    with pytest.raises(SystemExit, match="Host writer"):
        client.usage()
    mount.update(mountPropagation="None", recursiveReadOnly="Enabled")
    assert client.usage() == 0
