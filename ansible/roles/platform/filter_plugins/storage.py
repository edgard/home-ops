"""Check GitOps storage ownership against Kubernetes and the host's native ZFS inventory."""

import posixpath
import re
import runpy
from pathlib import Path
from uuid import UUID

from ansible.errors import AnsibleFilterError
from kubernetes.utils.quantity import parse_quantity

claims = runpy.run_path(str(Path(__file__).resolve().parents[1] / "files/claims.py"))
WORKSTATION = claims["WORKSTATION"]


def require(condition, message):
    if not condition:
        raise AnsibleFilterError(message)


def guid(value):
    return isinstance(value, str) and value.isdecimal() and 0 < int(value) < 2**64


def claim_key(resource):
    meta = resource["metadata"]
    return f"{meta['namespace']}/{meta['name']}"


def recovery_claims(document, pool_guid):
    """Validate the operator's recovery evidence before rendering it into a Pod."""
    require(
        isinstance(document, dict),
        "Supply a recovery file or explicitly request a first-ever empty site",
    )
    require(document.get("pool_guid") == pool_guid, "Recovery pool GUID differs")
    rows = document.get("claims")
    require(
        isinstance(rows, list) and rows, "Missing operator recovery claim inventory"
    )
    require(
        all(r["verification"] == "retained-checksum" for r in rows),
        "Manual evidence requires checksum verification of retained data",
    )
    names, uids = set(), set()
    for row in rows:
        name = f"{row['namespace']}/{row['name']}"
        uid = row["uid"]
        require(
            re.fullmatch(r"[a-z0-9.-]+/[a-z0-9.-]+", name)
            and name not in names
            and uid not in uids
            and str(UUID(uid)) == uid
            and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}", row["snapshot"])
            and re.fullmatch(
                r"pvc-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}",
                row.get("handle", "pvc-" + uid),
            )
            and guid(row["dataset_guid"])
            and guid(row["snapshot_guid"]),
            f"Invalid or duplicate recovery identity for {name}",
        )
        names.add(name)
        uids.add(uid)
    return rows


def empty_appdata_spec(spec):
    return (
        spec.get("storageClassName") == "zfs-appdata"
        and spec.get("accessModes") == ["ReadWriteOnce"]
        and spec.get("volumeMode", "Filesystem") == "Filesystem"
        and not any(
            spec.get(k)
            for k in (
                "dataSource",
                "dataSourceRef",
                "selector",
                "volumeAttributesClassName",
            )
        )
    )


def require_prepared_claim(claim, desired_spec, cluster_uid):
    """Only this installation's original, chart-compatible PVC may be resumed."""
    meta, spec = claim["metadata"], claim["spec"]
    phase = claim.get("status", {}).get("phase")
    size = spec.get("resources", {}).get("requests", {}).get("storage")
    require(
        meta.get("annotations", {}).get("home-ops.edgard.org/recovery-claim")
        == cluster_uid
        and not meta.get("deletionTimestamp")
        and str(UUID(meta["uid"])) == meta["uid"]
        and empty_appdata_spec(spec)
        and size
        and parse_quantity(size)
        == parse_quantity(desired_spec["resources"]["requests"]["storage"])
        and (
            phase == "Bound"
            or (
                phase == "Pending"
                and not spec.get("volumeName")
                and not meta.get("annotations", {}).get(
                    "volume.kubernetes.io/selected-node"
                )
            )
        ),
        f"Cannot resume {claim_key(claim)}: ownership, claim spec or provisioning state differs",
    )


def require_empty_site_inventory(pvs, zvols, datasets, bound_pvs, handles):
    """All appdata records must be accounted for before issuing a create."""
    appdata_pvs = {
        name
        for name, pv in pvs.items()
        if pv["spec"].get("storageClassName") == "zfs-appdata"
        or pv["spec"].get("csi", {}).get("driver") == "zfs.csi.openebs.io"
    }
    require(
        appdata_pvs == set(bound_pvs)
        and set(zvols) == set(handles)
        and set(datasets)
        == {"dpool/k8s"} | {"dpool/k8s/" + handle for handle in handles},
        "Empty-site preparation found unaccounted PVs, OpenEBS volumes or native datasets; inspect existing storage",
    )


def native_datasets(dataset_log):
    datasets = {}
    for line in dataset_log.splitlines():
        path, kind, identity = line.split("\t")
        require(guid(identity) and path not in datasets, "Invalid native ZFS inventory")
        datasets[path] = (kind, identity)
    return datasets


def require_storage_class(resources):
    classes = {r["metadata"]["name"]: r for r in resources["StorageClass"]}
    sc = classes.get("zfs-appdata", {})
    default_classes = {
        name
        for name, item in classes.items()
        if item["metadata"]
        .get("annotations", {})
        .get("storageclass.kubernetes.io/is-default-class")
        == "true"
    }
    require(
        default_classes == {"zfs-appdata"}
        and sc.get("provisioner") == "zfs.csi.openebs.io"
        and sc.get("reclaimPolicy") == "Retain"
        and sc.get("volumeBindingMode") == "WaitForFirstConsumer"
        and sc.get("parameters", {}).get("poolname") == "dpool/k8s"
        and sc["parameters"].get("fstype") == "zfs"
        and sc["parameters"].get("shared") == "yes",
        "Unexpected OpenEBS StorageClass",
    )


def require_retained_binding(claim, pvs, selector):
    key = claim_key(claim)
    require(claim.get("status", {}).get("phase") == "Bound", f"Unbound claim {key}")
    meta, spec = claim["metadata"], claim["spec"]
    uid, volume = meta["uid"], spec.get("volumeName")
    pv = pvs.get(volume, {})
    ref = pv.get("spec", {}).get("claimRef", {})
    require(
        str(UUID(uid)) == uid
        and not meta.get("deletionTimestamp")
        and spec.get("accessModes") == ["ReadWriteOnce"]
        and spec.get("volumeMode", "Filesystem") == "Filesystem"
        and pv.get("status", {}).get("phase") == "Bound"
        and not pv["metadata"].get("deletionTimestamp")
        and pv["spec"].get("persistentVolumeReclaimPolicy") == "Retain"
        and pv["spec"].get("accessModes") == ["ReadWriteOnce"]
        and pv["spec"].get("volumeMode", "Filesystem") == "Filesystem"
        and (ref.get("namespace"), ref.get("name"), ref.get("uid"))
        == (meta["namespace"], meta["name"], uid),
        f"Wrong retained binding for {key}",
    )
    affinity = (
        pv["spec"].get("nodeAffinity", {}).get("required", {}).get("nodeSelectorTerms")
    )
    require(
        affinity
        == [
            {
                "matchExpressions": [
                    {"key": selector, "operator": "In", "values": ["homelab"]}
                ]
            }
        ],
        f"Wrong volume node affinity for {key}",
    )
    return pv


def verified_csi(claim, pv, zvols, datasets, handles):
    key = claim_key(claim)
    spec = claim["spec"]
    csi = pv["spec"].get("csi", {})
    handle = csi.get("volumeHandle", "")
    require(
        re.fullmatch(r"pvc-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", handle)
        and handle not in handles,
        f"Missing, invalid or shared CSI volume handle for {key}",
    )
    ds = datasets.get("dpool/k8s/" + handle, ("", ""))
    zvol = zvols.get(handle, {})
    backend = zvol.get("spec", {})
    require(
        spec.get("storageClassName")
        == pv["spec"].get("storageClassName")
        == "zfs-appdata"
        and spec.get("dataSource") is None
        and spec.get("dataSourceRef") is None
        and csi.get("driver") == "zfs.csi.openebs.io"
        and csi.get("fsType") == "zfs"
        and tuple(
            backend.get(k)
            for k in ("ownerNodeID", "poolName", "volumeType", "fsType", "shared")
        )
        == ("homelab", "dpool/k8s", "DATASET", "zfs", "yes")
        and zvol.get("status", {}).get("state") == "Ready"
        and not zvol["metadata"].get("deletionTimestamp")
        and ds[0] == "filesystem",
        f"Wrong CSI volume or native dataset for {key}",
    )
    return handle, ds[1]


def workstation_bindings(pvcs, pvs, *, cold, halted):
    """Keep these claims out of CSI recovery even when only one disk survives."""
    for key, claim in pvcs.items():
        name = claim["spec"].get("volumeName")
        if name in WORKSTATION:
            require(key == f"workstations/{name}", f"Foreign claim for {name}")
    for name, (size, path) in WORKSTATION.items():
        key = f"workstations/{name}"
        claim, pv = pvcs.get(key), pvs.get(name)
        if not claim:
            require(not pv, f"Orphan workstation PV {name}")
            continue
        require(
            not claim["metadata"].get("deletionTimestamp")
            and claim["spec"] == claims["workstation_claim"](name),
            f"Wrong workstation claim {key}",
        )
        if not pv:
            require(claim["status"]["phase"] == "Pending", f"Missing PV for {key}")
            continue
        verified = require_retained_binding(claim, pvs, "kubernetes.io/hostname")
        spec = verified["spec"]
        require(
            spec.get("storageClassName", "") == ""
            and spec.get("local") == {"path": path}
            and parse_quantity(spec["capacity"]["storage"]) == parse_quantity(size),
            f"Wrong workstation PV for {key}",
        )
        require(not cold or halted, f"Cold release requires Halted for {key}")


def storage_bindings(desired, inventory, dataset_log, recovery, mode, halted=False):
    preparing = mode == "prepare"
    fresh = preparing or mode == "empty"
    require(all(r["api_found"] for r in inventory), "Missing Kubernetes or CSI API")
    resources = {r["item"]["kind"]: r["resources"] for r in inventory}
    cluster_uid = resources["Namespace"][0]["metadata"]["uid"]
    datasets = native_datasets(dataset_log)
    manifests = {claim_key(c): c for c in desired}
    expected = set(manifests)
    require(
        expected and len(expected) == len(desired),
        "Missing or duplicated desired claim",
    )
    pvcs = {claim_key(r): r for r in resources["PersistentVolumeClaim"]}
    static = {"media/media": "/var/mnt/dpool/media"}
    if "backup-system/backup-store" in pvcs:
        static["backup-system/backup-store"] = "/var/mnt/dpool/backups"
    pvs = {r["metadata"]["name"]: r for r in resources["PersistentVolume"]}
    workstation_bindings(pvcs, pvs, cold=fresh or bool(recovery), halted=halted)
    zvols = {r["metadata"]["name"]: r for r in resources["ZFSVolume"]}
    require_storage_class(resources)
    required = set(static) if preparing else expected | set(static)
    if absent := sorted(required - pvcs.keys()):
        raise AnsibleFilterError(f"Missing required PVCs: {', '.join(absent)}")
    managed = {
        k
        for k, v in pvcs.items()
        if (fresh or v["metadata"]["namespace"] != "backup-system")
        and v["spec"].get("storageClassName") == "zfs-appdata"
    }
    if fresh or recovery:
        require(
            managed <= expected if preparing else managed == expected,
            "Unexpected or missing appdata claims before first release",
        )
    evidence = {f"{r['namespace']}/{r['name']}": r for r in recovery}
    if recovery:
        require(
            set(evidence) == expected,
            "Supply recovery evidence for every current appdata claim",
        )
    bound, missing = [], []
    bound_pvs, handles = set(), set()
    for key in sorted(expected | managed | set(static)):
        claim = pvcs.get(key, {})
        if fresh and key in expected:
            desired_spec = manifests[key]["spec"]
            require(
                empty_appdata_spec(desired_spec) and not desired_spec.get("volumeName"),
                f"Chart claim {key} requests a different storage source",
            )
            if preparing and not claim:
                missing.append(manifests[key])
                continue
            require_prepared_claim(claim, desired_spec, cluster_uid)
            if preparing and claim["status"]["phase"] == "Pending":
                continue
        pv = require_retained_binding(
            claim,
            pvs,
            "kubernetes.io/hostname" if key in static else "openebs.io/nodeid",
        )
        meta, spec = claim["metadata"], claim["spec"]
        uid, volume = meta["uid"], spec["volumeName"]
        if key in static:
            require(
                not spec.get("storageClassName")
                and not pv["spec"].get("storageClassName")
                and volume == meta["name"]
                and pv["spec"].get("local", {}).get("path") == static[key],
                f"Wrong shared volume for {key}",
            )
            continue
        handle, dataset_guid = verified_csi(claim, pv, zvols, datasets, handles)
        if fresh:
            require(
                handle == "pvc-" + uid,
                f"Fresh PVC {key} has a different provisioning UID",
            )
        if recovery:
            require(
                evidence[key]["uid"] == uid
                and evidence[key].get("handle", "pvc-" + uid) == handle
                and evidence[key]["dataset_guid"] == dataset_guid,
                f"Recovered handle or dataset changed for {key}",
            )
        bound.append(
            {"namespace": meta["namespace"], "name": meta["name"], "handle": handle}
        )
        bound_pvs.add(volume)
        handles.add(handle)
    if fresh:
        require_empty_site_inventory(pvs, zvols, datasets, bound_pvs, handles)
    return {"bound": bound, "missing": missing}


def overlaps_pool(path, mount, roots=("/var/mnt/dpool", "/var/mnt/hermes")):
    if (
        mount.get("readOnly") is True
        and mount.get("recursiveReadOnly") == "Enabled"
        and mount.get("mountPropagation", "None") == "None"
    ):
        return False
    # Dynamic subpaths cannot narrow the possible host paths at inspection time.
    subpath = "" if mount.get("subPathExpr") else mount.get("subPath", "")
    target = posixpath.normpath("/" + (path + "/" + subpath).lstrip("/"))
    return any(posixpath.commonpath([target, r]) in (target, r) for r in roots)


def recovery_consumers(results, namespaces):
    # The bootstrap CSI driver needs host mount propagation before claims exist.
    driver = "kube-system/zfs-localpv-node"
    driver_uid = next(
        (
            obj["metadata"].get("uid")
            for result in results
            for obj in result.get("resources", [])
            if obj["kind"] == "DaemonSet" and claim_key(obj) == driver
        ),
        None,
    )
    offenders = []
    for result in results:
        require(result["api_found"], f"Missing {result['item']['kind']} API")
        for obj in result["resources"]:
            kind, spec, status = obj["kind"], obj.get("spec", {}), obj.get("status", {})
            name = claim_key(obj)
            if kind in ("Application", "ApplicationSet"):
                offenders.append(f"{kind} {name}")
                continue
            app_namespace = (
                obj["metadata"]["namespace"] in namespaces
                or obj["metadata"]["namespace"] == "backup-system"
            )
            if kind == "Job" and any(
                c["type"] in ("Complete", "Failed") and c["status"] == "True"
                for c in status.get("conditions", [])
            ):
                continue
            if kind == "Pod" and status.get("phase") in ("Failed", "Succeeded"):
                continue
            templates = spec.get("volumeClaimTemplates")
            if kind == "CronJob":
                spec = spec["jobTemplate"]["spec"]
            template = obj if kind == "Pod" else spec["template"]
            pod = template["spec"]
            driver_owner = (
                kind == "DaemonSet"
                and name == driver
                or (
                    kind == "Pod"
                    and obj["metadata"]["namespace"] == "kube-system"
                    and driver_uid
                    and any(
                        owner.get("controller")
                        and owner["kind"] == "DaemonSet"
                        and owner["name"] == "zfs-localpv-node"
                        and owner["uid"] == driver_uid
                        for owner in obj["metadata"].get("ownerReferences", [])
                    )
                )
            )
            used = app_namespace and bool(templates)
            for volume in pod.get("volumes", []):
                claim = volume.get("persistentVolumeClaim", {}).get("claimName")
                path = volume.get("hostPath", {}).get("path", "")
                if claim and app_namespace:
                    used = True
                if path and any(
                    overlaps_pool(path, m)
                    and not (
                        driver_owner
                        and pod.get("serviceAccountName") == "openebs-zfs-node-sa"
                        and path == "/"
                        and c.get("name") in ("verify-storage", "openebs-zfs-plugin")
                        and m
                        == {
                            "name": "host-root",
                            "mountPath": "/host",
                            "mountPropagation": "HostToContainer",
                            "readOnly": True,
                        }
                    )
                    for c in pod.get("initContainers", [])
                    + pod["containers"]
                    + pod.get("ephemeralContainers", [])
                    for m in c.get("volumeMounts", [])
                    if m["name"] == volume["name"]
                ):
                    used = True
            if used:
                offenders.append(f"{kind} {name}")
    return offenders


class FilterModule:
    def filters(self):
        return {
            "platform_recovery_claims": recovery_claims,
            "platform_storage_bindings": storage_bindings,
            "platform_recovery_consumers": recovery_consumers,
        }
