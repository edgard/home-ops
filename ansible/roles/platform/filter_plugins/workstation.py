"""Fence guest writers during cold recovery and protect retained disks at teardown."""

import json
import posixpath
import runpy
from pathlib import Path

from ansible.errors import AnsibleFilterError

WORKSTATION = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "files/claims.py")
)["WORKSTATION"]


def require_retired(pvs, pvcs):
    for pv in pvs:
        name, spec = pv["metadata"]["name"], pv["spec"]
        if spec.get("csi", {}).get("driver") == "zfs.csi.openebs.io":
            raise AnsibleFilterError(f"Retire OpenEBS volume {name} before teardown")
        if name in WORKSTATION or spec.get("claimRef", {}).get("name") in WORKSTATION:
            raise AnsibleFilterError(f"Retained workstation volume {name}")
        for source in ("local", "hostPath"):
            if source not in spec:
                continue
            path = posixpath.normpath("/" + spec[source]["path"].lstrip("/"))
            for _, directory in WORKSTATION.values():
                root = posixpath.dirname(directory)
                if posixpath.commonpath([path, root]) in (path, root):
                    raise AnsibleFilterError(
                        f"Volume {name} overlaps workstation storage"
                    )
    for pvc in pvcs:
        meta = pvc["metadata"]
        if meta["name"] in WORKSTATION or pvc["spec"].get("volumeName") in WORKSTATION:
            raise AnsibleFilterError(
                f"Retained workstation claim {meta['namespace']}/{meta['name']}"
            )


def workstation_idle(results, crds, lock_uid):
    inventory = {}
    for result in results:
        if result.get("skipped"):
            continue
        data = json.loads(result["stdout"])
        if data["metadata"].get("continue") or not isinstance(data["items"], list):
            raise AnsibleFilterError("Incomplete workstation inventory")
        inventory[data["kind"]] = data["items"]

    def resources(kind):
        if kind + "List" not in inventory:
            raise AnsibleFilterError(f"Missing {kind} API inventory")
        return inventory[kind + "List"]

    if any(name.partition(".")[2] == "kubevirt.io" for name in crds):
        if resources("VirtualMachineInstance"):
            raise AnsibleFilterError(
                "Retire all VirtualMachineInstances before proceeding"
            )
        for vm in resources("VirtualMachine"):
            spec, status = vm["spec"], vm.get("status", {})
            if (
                spec.get("runStrategy") != "Halted"
                or spec.get("running")
                or status.get("stateChangeRequests")
                or status.get("created")
                or status.get("ready")
                or status.get("printableStatus", "Stopped") != "Stopped"
            ):
                raise AnsibleFilterError(
                    f"Stop VirtualMachine {vm['metadata']['name']} first"
                )
    if any(
        p["status"].get("phase") not in ("Succeeded", "Failed")
        for p in resources("Pod")
    ):
        raise AnsibleFilterError("Wait for virt-launcher pods to stop")

    locks = resources("ConfigMap")
    if lock_uid is None:
        if locks:
            raise AnsibleFilterError("A storage operation holds platform-storage-lock")
        require_retired(
            resources("PersistentVolume"), resources("PersistentVolumeClaim")
        )
        if "zfsvolumes.zfs.openebs.io" in crds and resources("ZFSVolume"):
            raise AnsibleFilterError("Retire all OpenEBS ZFSVolumes before teardown")
    elif (
        not lock_uid
        or len(locks) != 1
        or locks[0]["metadata"]["uid"] != lock_uid
        or locks[0]["metadata"].get("deletionTimestamp")
    ):
        raise AnsibleFilterError("Lost platform-storage-lock during cold recovery")
    return True


class FilterModule:
    def filters(self):
        return {"platform_workstation_idle": workstation_idle}
