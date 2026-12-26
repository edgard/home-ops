"""Small data and credential guards applied to actual deployment output."""

import runpy
from pathlib import Path

import yaml

from validation.sources import SourceError, require


def check_resources(documents):
    for doc in documents:
        kind, spec = doc.get("kind"), doc.get("spec", {})
        label = f"{kind}/{doc.get('metadata', {}).get('name', 'unnamed')}"
        if kind == "Secret":
            require(
                not any(
                    value
                    for field in ("data", "stringData")
                    for value in doc.get(field, {}).values()
                ),
                f"{label}: populated Secret",
            )
        if kind not in {"Deployment", "StatefulSet"}:
            continue
        pod = spec.get("template", {}).get("spec", {})
        require(
            not spec.get("volumeClaimTemplates"),
            f"unsupported claim templates: {label}",
        )
        claims = [
            volume["persistentVolumeClaim"]
            for volume in pod.get("volumes", [])
            if "persistentVolumeClaim" in volume
        ]
        app_template = (
            doc.get("metadata", {})
            .get("labels", {})
            .get("helm.sh/chart", "")
            .startswith("app-template-")
        )
        if app_template and claims:
            require(spec.get("replicas", 1) == 1, f"{label}: PVC workload replicas")
            if kind == "Deployment":
                require(
                    spec.get("strategy", {}).get("type") == "Recreate",
                    f"{label}: PVC workload requires Recreate",
                )
        if any(claim.get("claimName") == "media" for claim in claims):
            require(
                pod.get("securityContext", {}).get("fsGroup") == 0,
                f"{label}: shared media group",
            )
            require(
                pod.get("securityContext", {}).get("fsGroupChangePolicy")
                == "OnRootMismatch",
                f"{label}: preserve shared media ownership",
            )


def check_paperless(values, documents):
    controllers = values["controllers"]
    main = controllers["main"]["containers"]["app"]["env"]
    gpt = controllers["gpt"]["containers"]["app"]["env"]
    require(gpt.get("PDF_REPLACE", "false") == "false", "Paperless: preserve PDFs")
    require(int(gpt.get("OCR_LIMIT_PAGES", 5)) == 0, "Paperless: complete OCR")
    require(
        gpt.get("PRESERVE_EXISTING_METADATA") == "true",
        "Paperless: preserve existing metadata",
    )
    durable = []
    for doc in documents:
        if doc.get("kind") not in {"Deployment", "StatefulSet"}:
            continue
        pod = doc["spec"]["template"]["spec"]
        persistent = {
            volume["name"]
            for volume in pod.get("volumes", [])
            if "persistentVolumeClaim" in volume
        }
        for container in pod.get("containers", []):
            if container.get("image", "").startswith("icereed/paperless-gpt:"):
                identity = pod.get("securityContext", {}) | container.get(
                    "securityContext", {}
                )
                require(
                    identity.get("runAsUser") == int(main["USERMAP_UID"]),
                    "Paperless: shared data user",
                )
                require(
                    identity.get("runAsGroup") == int(main["USERMAP_GID"]),
                    "Paperless: shared data group",
                )
                durable.append(
                    {
                        mount["mountPath"]
                        for mount in container.get("volumeMounts", [])
                        if mount["name"] in persistent
                        and not mount.get("readOnly", False)
                    }
                )
    require(
        len(durable) == 1 and {"/app/config", "/app/prompts", "/app/db"} <= durable[0],
        "Paperless: GPT config, prompts and history require writable PVC mounts",
    )


def check_velero_coverage(rendered_apps, raw):
    """Every appdata claim must be covered by both schedules, including new namespaces."""
    claims = [
        (doc["metadata"].get("namespace", namespace), doc)
        for (namespace, _), documents in rendered_apps.items()
        for doc in documents
        if doc["kind"] == "PersistentVolumeClaim"
    ]
    claims.extend(
        (doc["metadata"]["namespace"], doc)
        for doc in raw
        if doc["kind"] == "PersistentVolumeClaim"
    )
    # Exercise production discovery against these renders without another Helm pull.
    root = Path(__file__).resolve().parents[1]
    recovery = runpy.run_path(str(root / "ansible/roles/platform/files/claims.py"))
    desired = recovery["render_claims"](root, rendered_apps)
    actual = {
        (c["metadata"]["namespace"], c["metadata"]["name"]): c["spec"] for c in desired
    }
    expected = {}
    seen = set()
    for ns, doc in claims:
        key = ns, doc["metadata"]["name"]
        require(key not in seen, f"duplicate PVC {key}")
        seen.add(key)
        if ns == "workstations":
            require(
                doc in raw
                and key in recovery["STATIC"]
                and doc["spec"] == recovery["workstation_claim"](key[1]),
                f"unexpected workstation PVC {key}",
            )
        if key not in recovery["STATIC"]:
            expected[key] = {"storageClassName": "zfs-appdata"} | doc["spec"]
    for key in actual.keys() | expected.keys():
        require(
            actual.get(key) == expected.get(key), f"recovery inventory mismatch: {key}"
        )
    schedules = {
        doc["metadata"]["name"]: doc["spec"]["template"]
        for doc in rendered_apps["backup-system", "velero"]
        if doc["kind"] == "Schedule"
    }
    require(
        {"velero-daily", "velero-monthly"} <= schedules.keys(),
        "missing Velero schedule",
    )
    policies = {
        doc["metadata"]["name"]: doc["data"]
        for doc in raw
        if doc["kind"] == "ConfigMap"
        and doc["metadata"].get("namespace") == "backup-system"
    }
    snapshot_classes = {
        doc["metadata"]["name"]: doc["driver"]
        for doc in raw
        if doc["kind"] == "VolumeSnapshotClass"
    }
    required_resources = {"persistentvolumeclaims", "datauploads.velero.io"}
    for name in ("velero-daily", "velero-monthly"):
        backup = schedules[name]
        require(
            "workstations" not in backup["includedNamespaces"],
            f"{name}: workstation disks have separate recovery",
        )
        require(
            backup["snapshotMoveData"] and backup["snapshotVolumes"] is False,
            f"{name}: expected policy-driven data movement",
        )
        require(
            required_resources <= set(backup["includedNamespaceScopedResources"]),
            f"{name}: PVCs and DataUploads must be included",
        )
        require(
            backup["resourcePolicy"]["kind"] == "ConfigMap",
            f"{name}: missing volume policy",
        )
        try:
            policy = yaml.safe_load(
                next(iter(policies[backup["resourcePolicy"]["name"]].values()))
            )
        except yaml.YAMLError:
            raise SourceError(f"{name}: invalid volume policy YAML") from None
        first = policy["volumePolicies"][0]
        require(
            first["conditions"]
            == {"storageClass": ["zfs-appdata"], "pvcPhase": ["Bound"]}
            and first["action"]["type"] == "snapshot"
            and first["action"]["parameters"]["dataMover"] == "velero-fs",
            f"{name}: expected CSI filesystem mover for bound appdata",
        )
        snapshot_class = first["action"]["parameters"].get("snapshotClass")
        require(
            snapshot_class == "velero-zfs"
            and snapshot_classes.get(snapshot_class) == "zfs.csi.openebs.io",
            f"{name}: expected the velero-zfs OpenEBS snapshot class",
        )
        # These schedules protect every appdata claim in the selected namespaces.
        # Extra selectors would require evaluating other resources or labels.
        require(
            not any(
                backup.get(field)
                for field in (
                    "labelSelector",
                    "orLabelSelectors",
                    "excludedNamespaces",
                    "includedResources",
                    "excludedResources",
                    "excludedNamespaceScopedResources",
                )
            )
            and not policy.get("includeExcludePolicy"),
            f"{name}: cannot verify extra backup filters",
        )
        excluded = set()
        for entry in policy.get("namespacedFilterPolicies", []):
            require(
                set(entry) == {"namespaces", "resourceFilters"},
                f"{name}: unexpected namespace filter",
            )
            for rule in entry["resourceFilters"]:
                require(
                    rule.get("kinds") == ["persistentvolumeclaims"]
                    and set(rule) == {"kinds", "excludedNames"},
                    f"{name}: expected an explicit static PVC exclusion",
                )
                excluded.update(
                    (ns, claim)
                    for ns in entry["namespaces"]
                    for claim in rule["excludedNames"]
                )
        static = {
            (ns, doc["metadata"]["name"])
            for ns, doc in claims
            if ns in backup["includedNamespaces"]
            and doc["spec"].get("storageClassName") not in (None, "zfs-appdata")
        }
        require(excluded == static, f"{name}: exclusions differ from static PVCs")
        for namespace, doc in claims:
            key = namespace, doc["metadata"]["name"]
            selected = (
                namespace in backup["includedNamespaces"]
                and key not in excluded
                and doc["metadata"]
                .get("labels", {})
                .get("velero.io/exclude-from-backup")
                != "true"
            )
            appdata = doc["spec"].get("storageClassName") in (None, "zfs-appdata")
            require(
                appdata == selected,
                f"{name}: unexpected PVC selection for {namespace}/{key[1]}",
            )
