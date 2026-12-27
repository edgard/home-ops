"""Check the live workstation fence and create only missing UID-reserved PVs."""

import json
import os
import runpy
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
roots = [str(Path(directory).parent) for _, directory in WORKSTATION.values()]
overlaps_pool = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "filter_plugins/storage.py")
)["overlaps_pool"]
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
    return subprocess.check_output(
        [*kubectl, "create", "-f", "-", "-o", "jsonpath={.metadata.uid}"],
        input=json.dumps(obj).encode(),
    ).decode()


def check_lock():
    lock = get("configmap", "platform-storage-lock", "-n", "kube-system")["metadata"]
    require(
        lock["uid"] == os.environ["LOCK_UID"] and not lock.get("deletionTimestamp"),
        "Storage lock lost",
    )
    require(
        get("node", "homelab")["status"]["nodeInfo"]["bootID"] == os.environ["BOOT"],
        "Node rebooted",
    )


def disconnected(spec):
    template = spec["template"]["spec"]
    devices = template["domain"]["devices"]
    require(
        devices.get("autoattachPodInterface") is False
        and not devices.get("interfaces")
        and not template.get("networks"),
        "Disconnect the retained guest before binding",
    )
    require(
        devices.get("autoattachSerialConsole") is True
        and devices.get("logSerialConsole") is False,
        "Attach the rescue serial console without logging",
    )


def check_rescue_guard():
    source = subprocess.check_output(
        ["git", "show", "HEAD:ansible/roles/platform/files/hermes-rescue.yaml"]
    )
    policy, binding = yaml.safe_load_all(source)
    for expected in (policy, binding):
        kind = expected["kind"]
        live = get(kind.lower(), expected["metadata"]["name"])
        meta = live["metadata"]
        require(
            meta.get("uid")
            and not meta.get("deletionTimestamp")
            and not meta.get("ownerReferences")
            and "argocd.argoproj.io/tracking-id" not in meta.get("annotations", {})
            and live["spec"] == expected["spec"],
            f"Missing or changed independent Hermes rescue {kind}",
        )
        if expected is policy:
            status = live.get("status", {})
            require(
                meta.get("generation")
                and status.get("observedGeneration") == meta["generation"]
                and status.get("typeChecking") in ({}, {"expressionWarnings": []})
                and not status.get("conditions"),
                "Unverified Hermes rescue policy status",
            )


def protect():
    check_lock()
    vm = namespaced("vm", "hermes")
    require(
        vm["spec"]["runStrategy"] == "Halted"
        and not vm["metadata"].get("deletionTimestamp")
        and not vm["spec"].get("running")
        and vm["status"]["printableStatus"] == "Stopped"
        and not vm["status"].get("created")
        and not vm["status"].get("ready")
        and not vm["status"].get("stateChangeRequests")
        and not get("vmi", "-A")["items"],
        "Stop the guest",
    )
    rescue = os.environ.get("RESCUE") == "true"
    if rescue:
        disconnected(vm["spec"])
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
        desired = yaml.safe_load(source)["rawResources"]["hermes"]["manifest"]["spec"]
        require(desired["runStrategy"] == "Halted", "Git must be Halted")
        if rescue:
            disconnected(desired)
    if rescue:
        check_rescue_guard()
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


def usage(helper_uid=None):
    ephemeral = 0
    kinds = (
        "pods,replicationcontrollers,deployments.apps,replicasets.apps,"
        "statefulsets.apps,daemonsets.apps,jobs.batch,cronjobs.batch"
    )
    for obj in get(kinds, "-A")["items"]:
        kind, meta, spec = obj["kind"], obj["metadata"], obj["spec"]
        status = obj.get("status", {})
        if kind == "Pod" and status.get("phase") in ("Succeeded", "Failed"):
            continue
        if kind == "Job" and any(
            c["type"] in ("Complete", "Failed") and c["status"] == "True"
            for c in status.get("conditions", [])
        ):
            continue
        if kind == "CronJob":
            spec = spec["jobTemplate"]["spec"]
        if kind != "Pod":
            spec = spec["template"]["spec"]
        containers = (
            spec["containers"]
            + spec.get("initContainers", [])
            + spec.get("ephemeralContainers", [])
        )
        if kind == "Pod":
            if helper_uid and meta["uid"] == helper_uid:
                require(
                    len(containers) == 1 and containers[0]["name"] == "prepare",
                    "Unexpected disk helper consumer",
                )
                continue
            for container in containers:
                ephemeral += parse_quantity(
                    container.get("resources", {})
                    .get("requests", {})
                    .get("ephemeral-storage", "0")
                )
        for volume in spec.get("volumes", []):
            if (
                meta["namespace"] in ("workstations", "hermes-smoke")
                and volume.get("persistentVolumeClaim", {}).get("claimName")
                in WORKSTATION
            ):
                raise SystemExit("Active claim consumer")
            if "hostPath" in volume and any(
                overlaps_pool(volume["hostPath"]["path"], m, roots)
                for c in containers
                for m in c.get("volumeMounts", [])
                if m["name"] == volume["name"]
            ):
                raise SystemExit(
                    f"Host writer: {kind} {meta['namespace']}/{meta['name']}"
                )
    return int(ephemeral)


def plan(helper_uid=None):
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
        "ephemeral": usage(helper_uid),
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
            if path and overlaps_pool(path, {}, roots):
                require(
                    name in [v["metadata"]["name"] for v in result["volumes"]],
                    "Overlapping PV " + name,
                )
    return result


def check_helper(name, uid, *, host_pid=False):
    pod = get("pod", name, "-n", "kube-system")
    require(
        pod["metadata"]["uid"] == uid
        and not pod["metadata"].get("deletionTimestamp")
        and pod["status"]["phase"] == "Running"
        and pod["spec"]["nodeName"] == "homelab"
        and pod["spec"].get("hostPID", False) is host_pid
        and pod["spec"]["automountServiceAccountToken"] is False,
        f"Storage helper changed: {name}",
    )


def recheck(before, action="check"):
    current = plan(os.environ["HELPER_UID"])
    require(
        all(current[k] == before[k] for k in ("vm", "volumes", "bindings")),
        "Claim, binding or guest changed",
    )
    # The disk helper's bind mounts can outlive a host or kubelet remount.
    observer = os.environ["OBSERVER"]
    check_helper(observer, os.environ["OBSERVER_UID"], host_pid=True)
    receipt = subprocess.check_output(
        [
            *kubectl,
            "exec",
            "-n",
            "kube-system",
            observer,
            "--",
            "sh",
            "-e",
            "/tmp/hermes-layout.sh",
        ],
        text=True,
    )
    require(
        receipt.splitlines()
        == [f"hermes_dataset={os.environ['DATASET_GUID']}", os.environ["MOUNT_VIEWS"]],
        "Dataset or host/kubelet mounts changed",
    )
    helper = os.environ["HELPER"]
    check_helper(helper, os.environ["HELPER_UID"])
    check_lock()
    subprocess.run(
        [
            *kubectl,
            "exec",
            "-n",
            "kube-system",
            helper,
            "--",
            "bash",
            "/tmp/hermes-disk.sh",
            action,
            str(current["ephemeral"]),
            str(current["thin"]),
        ],
        check=True,
    )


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
            known[0]["immutable"]
            and not known[0]["metadata"].get("deletionTimestamp")
            and known[0]["data"] == data,
            "Inspect conflicting disk identities",
        )
    else:
        recheck(before)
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
        claim = volume["spec"]["claimRef"]
        disk = claim["name"].removeprefix("hermes-")
        if disk + "PVUID" not in before["bindings"]:
            recheck(before)
            before["bindings"][disk + "PVUID"] = install(volume)
            before["bindings"][disk + "ClaimUID"] = claim["uid"]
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

    recheck(before)
    require(len(before["bindings"]) == 4, "Expected two verified bindings")
    if not smoke:
        record = dict(
            before["bindings"],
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
    elif sys.argv[1] == "layout":
        usage()
        check_lock()
    elif sys.argv[1] in ("root", "projects"):
        recheck(json.load(sys.stdin), sys.argv[1])
    else:
        bind(json.load(sys.stdin), sys.argv[1])
