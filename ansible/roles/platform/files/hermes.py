"""Check the live workstation fence and create only missing UID-reserved PVs."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import UUID

import yaml
from claims import WORKSTATION, workstation_claim
from kubernetes.utils.quantity import parse_quantity

namespace = os.environ["HERMES_NAMESPACE"]
smoke = namespace == "hermes-smoke"
roots = ["/var/mnt/hermes", "/var/mnt/dpool/hermes-projects"]
kubectl = ["kubectl", "--context", os.environ["KUBE_CONTEXT"], "--request-timeout=15s"]


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def get(*args):
    return json.loads(subprocess.check_output([*kubectl, "get", *args, "-o", "json"]))


def namespaced(kind, name):
    return get(kind, name, "-n", namespace)


def install(obj):
    # A timeout may mean the object exists. Never apply or replace it on retry.
    subprocess.run(
        [*kubectl, "create", "-f", "-"],
        input=json.dumps(obj).encode(),
        check=True,
        stdout=subprocess.DEVNULL,
    )


def protect():
    lock = get("configmap", "platform-storage-lock", "-n", "kube-system")["metadata"]
    require(
        lock["uid"] == os.environ["LOCK_UID"] and not lock.get("deletionTimestamp"),
        "Storage lock lost",
    )
    require(
        get("node", "homelab")["status"]["nodeInfo"]["bootID"] == os.environ["BOOT"],
        "Node rebooted",
    )
    vm = namespaced("vm", "hermes")
    require(
        vm["spec"]["runStrategy"] == "Halted"
        and vm["status"]["printableStatus"] == "Stopped"
        and not vm["status"].get("stateChangeRequests")
        and not get("vmi", "-A")["items"],
        "Stop the guest",
    )
    if not smoke:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip()
        app = get("applications.argoproj.io", "hermes", "-n", "argocd")["status"][
            "sync"
        ]
        require(
            app["status"] == "Synced" and app["revisions"][1:] == [revision, revision],
            "Use the synced revision",
        )
        require(
            subprocess.check_output(
                ["git", "ls-remote", "origin", "refs/heads/master"], text=True
            ).split()[0]
            == revision,
            "Remote master changed",
        )
        source = subprocess.check_output(
            ["git", "show", "HEAD:apps/workstations/hermes/values.yaml"]
        )
        require(
            yaml.safe_load(source)["rawResources"]["hermes"]["manifest"]["spec"][
                "runStrategy"
            ]
            == "Halted",
            "Git must be Halted",
        )
    for kind in ("mutatingadmissionpolicy", "validatingadmissionpolicy"):
        require(
            get(kind + "binding", "hermes-launch-check")["spec"]["policyName"]
            == "hermes-launch-check",
            "Missing launcher gate",
        )
        policy = get(kind, "hermes-launch-check")
        require(
            policy["spec"]["failurePolicy"] == "Fail"
            and namespace
            in policy["spec"]["matchConstraints"]["namespaceSelector"][
                "matchExpressions"
            ][0]["values"],
            "Wrong launcher scope",
        )
    require(
        namespaced("cm", "hermes-launch-check-v1")["immutable"], "Missing launch check"
    )
    return vm["metadata"]["uid"]


def overlaps(path):
    return any(
        os.path.commonpath([os.path.normpath(path), r]) in (r, os.path.normpath(path))
        for r in roots
    )


def usage():
    ephemeral = 0
    for pod in get("pods", "-A")["items"]:
        if pod["status"]["phase"] in ("Succeeded", "Failed"):
            continue
        spec = pod["spec"]
        containers = (
            spec["containers"]
            + spec.get("initContainers", [])
            + spec.get("ephemeralContainers", [])
        )
        for container in containers:
            ephemeral += parse_quantity(
                container.get("resources", {})
                .get("requests", {})
                .get("ephemeral-storage", "0")
            )
        for volume in spec.get("volumes", []):
            if (
                pod["metadata"]["namespace"] == namespace
                and volume.get("persistentVolumeClaim", {}).get("claimName")
                in WORKSTATION
            ):
                raise SystemExit("Active claim consumer")
            if "hostPath" in volume and overlaps(volume["hostPath"]["path"]):
                for c in containers:
                    for m in c.get("volumeMounts", []):
                        if m["name"] == volume["name"]:
                            require(
                                m.get("readOnly")
                                and not m.get("mountPropagation") == "Bidirectional",
                                "Host writer: " + pod["metadata"]["name"],
                            )
    return int(ephemeral)


def plan():
    require(namespace in ("workstations", "hermes-smoke"), "Unexpected namespace")
    vm = protect()
    pvcs = get("pvc", "-A")["items"]
    pvs = {p["metadata"]["name"]: p for p in get("pv")["items"]}
    thin = sum(
        parse_quantity(c["spec"]["resources"]["requests"]["storage"])
        for c in pvcs
        if c["spec"].get("storageClassName") == "zfs-appdata"
    )
    result = {
        "vm": vm,
        "ephemeral": usage(),
        "thin": int(thin),
        "volumes": [],
        "bindings": {},
    }
    for name, (size, directory) in WORKSTATION.items():
        volume = name.replace("hermes-", "hermes-smoke-") if smoke else name
        if smoke:
            directory = str(Path(directory).with_name("smoke"))
        claim = namespaced("pvc", name)
        uid = claim["metadata"]["uid"]
        require(
            not claim["metadata"].get("deletionTimestamp")
            and claim["spec"] == dict(workstation_claim(name), volumeName=volume),
            "Unexpected claim " + name,
        )
        spec = {
            "claimRef": {"name": name, "namespace": namespace, "uid": uid},
            "capacity": {"storage": size},
            "accessModes": ["ReadWriteOnce"],
            "volumeMode": "Filesystem",
            "persistentVolumeReclaimPolicy": "Retain",
            "storageClassName": "",
            "local": {"path": directory},
            "nodeAffinity": {
                "required": {
                    "nodeSelectorTerms": [
                        {
                            "matchExpressions": [
                                {
                                    "key": "kubernetes.io/hostname",
                                    "operator": "In",
                                    "values": ["homelab"],
                                }
                            ]
                        }
                    ]
                }
            },
        }
        if volume in pvs:
            pv = pvs[volume]
            require(
                claim["status"]["phase"] == pv["status"]["phase"] == "Bound"
                and not pv["metadata"].get("deletionTimestamp"),
                "Unsettled PV " + volume,
            )
            require(
                all(
                    pv["spec"].get(k, "") == v
                    for k, v in spec.items()
                    if k != "claimRef"
                )
                and spec["claimRef"].items() <= pv["spec"]["claimRef"].items(),
                "Wrong PV " + volume,
            )
            disk = name.removeprefix("hermes-")
            require(
                os.environ[disk.upper() + "_ID"] != "new", "Never seed a bound volume"
            )
            result["bindings"][disk + "ClaimUID"] = uid
            result["bindings"][disk + "PVUID"] = pv["metadata"]["uid"]
        else:
            require(claim["status"]["phase"] == "Pending", "Missing PV " + volume)
        result["volumes"].append(
            {
                "apiVersion": "v1",
                "kind": "PersistentVolume",
                "metadata": {"name": volume},
                "spec": spec,
            }
        )
    for name, pv in pvs.items():
        for key in ("local", "hostPath"):
            path = pv["spec"].get(key, {}).get("path")
            if path and overlaps(path):
                require(
                    name in [v["metadata"]["name"] for v in result["volumes"]],
                    "Overlapping PV " + name,
                )
    return result


def bind(before, source):
    require(source.startswith("/dev/"), "Unexpected XFS source")
    data = {
        "rootUUID": str(UUID(os.environ["ROOT_ID"])),
        "projectsUUID": str(UUID(os.environ["PROJECTS_ID"])),
        "rootSource": source,
        "projectsSource": "dpool/hermes-projects",
        "rootBytes": str(128 << 30),
        "projectsBytes": str(512 << 30),
        "rootPath": "/mnt/hermes/" + ("smoke" if smoke else "root"),
        "projectsPath": "/smoke" if smoke else "/volume",
    }
    name = "hermes-disk-identity"
    known = get("cm", "-n", namespace, "--field-selector", "metadata.name=" + name)[
        "items"
    ]
    if known:
        require(
            known[0]["immutable"] and known[0]["data"] == data,
            "Inspect conflicting disk identities",
        )
    else:
        install(
            {
                "apiVersion": "v1",
                "kind": "ConfigMap",
                "metadata": {"name": name, "namespace": namespace},
                "immutable": True,
                "data": data,
            }
        )
    for volume in before["volumes"]:
        current = plan()
        require(
            current["volumes"] == before["volumes"] and current["vm"] == before["vm"],
            "Claim or guest changed",
        )
        if (
            namespaced("pvc", volume["spec"]["claimRef"]["name"])["status"]["phase"]
            == "Pending"
        ):
            install(volume)
            # The PV can report Bound several seconds before the claim does.
            subprocess.run(
                [
                    *kubectl,
                    "wait",
                    "-n",
                    namespace,
                    "pvc/" + volume["spec"]["claimRef"]["name"],
                    "--for=jsonpath={.status.phase}=Bound",
                    "--timeout=60s",
                    "--request-timeout=65s",
                ],
                check=True,
            )

    after = plan()
    require(
        after["vm"] == before["vm"]
        and after["volumes"] == before["volumes"]
        and before["bindings"].items() <= after["bindings"].items()
        and len(after["bindings"]) == 4,
        "Expected two verified bindings on the original claims",
    )
    if not smoke:
        record = dict(
            after["bindings"],
            dataset=data["projectsSource"],
            datasetGUID=os.environ["DATASET_GUID"],
            rootUUID=data["rootUUID"],
            projectsUUID=data["projectsUUID"],
        )
        with tempfile.NamedTemporaryFile(
            mode="w", prefix="hermes-storage-", suffix=".json", delete=False
        ) as out:
            json.dump(record, out)
        print(out.name)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps(plan()))
    else:
        bind(json.load(sys.stdin), sys.argv[1])
