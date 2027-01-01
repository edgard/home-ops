"""Resolve required Pod inputs after every source has rendered. Never log values."""

from validation.sources import SourceError

MEDIA = {"bazarr", "jellyfin", "qbittorrent", "radarr", "sonarr", "unpackerr"}
# Exact contracts for prerequisites outside the render (see validation/README.md).
EXTERNAL = {
    ("backup-system", "ConfigMap", "kube-root-ca.crt"): {"ca.crt"},
    ("backup-system", "ConfigMap", "backup-mirror-enrollment"): {
        "dataset-guid",
        "bucket",
    },
    ("kube-system", "ConfigMap", "storage-identity"): {"pool-guid", "system-disk"},
}
VOLUME_TYPES = {"configMap": "ConfigMap", "secret": "Secret"}


def delivery(doc):
    spec = doc["spec"]
    target = spec.get("target", {})
    name = target.get("name") or doc["metadata"]["name"]
    template = target.get("template") or {}
    fields = spec.get("data") or []
    keys = {item["secretKey"] for item in fields}
    if (
        spec.get("dataFrom")
        or not keys
        or len(keys) != len(fields)
        or any(set(item) != {"secretKey", "remoteRef"} for item in fields)
        or template
        and (
            not template.get("data")
            or template.get("templateFrom")
            or template.get("mergePolicy", "Replace") != "Replace"
        )
        or target.get("creationPolicy", "Owner") not in {"Owner", "Merge"}
    ):
        raise SourceError(
            f"Unsupported ExternalSecret delivery: {doc['metadata']['name']}"
        )
    return (
        name,
        set(template.get("data", keys)),
        target.get("creationPolicy") == "Merge",
    )


def pod_spec(doc):
    kind = doc["kind"]
    if kind == "Pod":
        return doc["spec"]
    if kind == "CronJob":
        return doc["spec"]["jobTemplate"]["spec"]["template"]["spec"]
    if kind in {
        "Deployment",
        "DaemonSet",
        "StatefulSet",
        "Job",
        "ReplicaSet",
        "ReplicationController",
    }:
        return doc["spec"]["template"]["spec"]
    return None


def check_pod(pod, ns, label, producers, used):
    def resolve(kind, ref, field):
        if ref.get("optional") is True:
            return None
        name = ref.get("name") or ref["secretName"]
        identity = (ns, kind, name)
        keys = producers.get(identity)
        if keys is None or ("key" in ref and ref["key"] not in keys):
            raise SourceError(
                f"{label} {field}: missing {kind}/{name}"
                + (f" key {ref['key']}" if "key" in ref else "")
            )
        used.add(identity)
        return keys

    for ref in pod.get("imagePullSecrets", []):
        resolve("Secret", ref, "imagePullSecrets")
    paths = {}
    for volume in pod.get("volumes", []):
        name = volume["name"]
        for source in volume.get("projected", {}).get("sources", [volume]):
            for key, kind in VOLUME_TYPES.items():
                if key not in source:
                    continue
                ref = source[key]
                field = f"volumes/{name}/{key}"
                keys = resolve(kind, ref, field)
                if keys is None:
                    continue
                files = paths.setdefault(name, set())
                if "items" not in ref:
                    files.update(keys)
                for item in ref.get("items", []):
                    resolve(kind, ref | {"key": item["key"]}, field + "/items")
                    files.add(item["path"])
    for group in ("initContainers", "containers", "ephemeralContainers"):
        for container in pod.get(group, []):
            field = f"{group}/{container['name']}"
            for key, kind in VOLUME_TYPES.items():
                for env in container.get("env", []):
                    if ref := env.get("valueFrom", {}).get(key + "KeyRef"):
                        resolve(kind, ref, field + "/env/" + env["name"])
                for env in container.get("envFrom", []):
                    if ref := env.get(key + "Ref"):
                        resolve(kind, ref, field + "/envFrom")
            for mount in container.get("volumeMounts", []):
                name = mount["name"]
                if name in paths and (
                    mount.get("subPathExpr")
                    or mount.get("subPath")
                    and mount["subPath"] not in paths[name]
                ):
                    raise SourceError(
                        f"{label} {field}/volumeMounts/{name}: unresolved subPath"
                    )


def check_media(app, doc, pod, maps):
    name = app + "-verify-media"
    label = f"media/{app}: invalid verifier {name}"
    cm = maps.get(("media", "ConfigMap", name))
    if (
        not cm
        or cm["metadata"].get("annotations", {}).get("argocd.argoproj.io/sync-wave")
        != "-1"
        or set(cm["data"]) != {"verify-media.sh"}
    ):
        raise SourceError(label)
    annotations = doc["metadata"].get("annotations", {})
    if annotations.get(
        "reloader.stakater.com/auto"
    ) != "true" and name not in annotations.get(
        "configmap.reloader.stakater.com/reload", ""
    ).split(","):
        raise SourceError(label)
    verifiers = [
        c for c in pod.get("initContainers", []) if c["name"] == "verify-media"
    ]
    if len(verifiers) != 1 or verifiers[0].get("command") != [
        "/bin/sh",
        "-e",
        "/verification/verify-media.sh",
    ]:
        raise SourceError(label)
    required = {
        "/storage-check": {
            "hostPath": {"path": "/run/home-ops-storage", "type": "DirectoryOrCreate"}
        },
        "/media": {"persistentVolumeClaim": {"claimName": "media"}},
        "/verification": {"configMap": {"name": name}},
    }
    for path, source in required.items():
        mounts = [
            m
            for m in verifiers[0].get("volumeMounts", [])
            if m["mountPath"] == path or m["mountPath"].startswith(path + "/")
        ]
        if len(mounts) != 1:
            raise SourceError(f"{label} mount {path}")
        mount = mounts[0]
        volumes = [v for v in pod.get("volumes", []) if v["name"] == mount["name"]]
        if (
            mount["mountPath"] != path
            or mount.get("readOnly") is not True
            or "subPath" in mount
            or "subPathExpr" in mount
            or volumes != [{"name": mount["name"], **source}]
        ):
            raise SourceError(f"{label} mount {path}")


def check_inputs(documents, manifests):
    producers = EXTERNAL.copy()
    maps = {}
    merges = {}
    pods = []
    used = set()
    verified = set()
    for ns, app, doc in documents:
        meta = doc["metadata"]
        ns = meta.get("namespace", ns)
        name, kind = meta["name"], doc["kind"]
        api_group = doc["apiVersion"].rpartition("/")[0]
        if (pod := pod_spec(doc)) is not None:
            pods.append((ns, app, doc, pod))
        if kind in ("ConfigMap", "Secret"):
            keys = set(doc.get("data") or {}) | set(
                doc.get("binaryData" if kind == "ConfigMap" else "stringData") or {}
            )
            if kind == "ConfigMap":
                maps[ns, kind, name] = doc
        elif kind == "ExternalSecret":
            name, keys, merge = delivery(doc)
            kind = "Secret"
            if merge:
                if (ns, kind, name) in merges:
                    raise SourceError(f"Duplicate delivery: {ns}/{name}")
                merges[ns, kind, name] = keys
                continue
        elif kind == "Certificate" and api_group == "cert-manager.io":
            name, kind, keys = (
                doc["spec"]["secretName"],
                "Secret",
                {"tls.crt", "tls.key"},
            )
        elif kind == "ServiceAccount" and api_group == "talos.dev":
            kind, keys = "Secret", {"talosconfig"}
        elif (ns, kind, name) == ("argocd", "Job", "argocd-redis-secret-init"):
            if pod["containers"][0].get("command") != [
                "argocd",
                "admin",
                "redis-initial-password",
            ]:
                raise SourceError("Unverified argocd-redis initializer")
            kind, name, keys = "Secret", "argocd-redis", {"auth"}
        elif (ns, kind, name) == (
            "platform-system",
            "Job",
            "envoy-gateway-gateway-helm-certgen",
        ):
            if pod["containers"][0].get("command") != ["envoy-gateway", "certgen"]:
                raise SourceError("Unverified Envoy certificate generator")
            kind, name, keys = "Secret", "envoy-gateway", set()
        else:
            continue
        identity = ns, kind, name
        if identity in producers:
            raise SourceError(f"Duplicate producer: {ns}/{kind}/{name}")
        producers[identity] = keys
    for identity, keys in merges.items():
        if identity not in producers or producers[identity] & keys:
            raise SourceError(f"Invalid Secret merge target: {identity}")
        producers[identity].update(keys)
    for ns, app, doc, pod in pods:
        label = f"{ns}/{doc['kind']}/{doc['metadata']['name']}"
        check_pod(pod, ns, label, producers, used)
        if ns == "media" and app in MEDIA and doc["kind"] == "Deployment":
            check_media(app, doc, pod, maps)
            verified.add(app)
    owned = {
        path.parent.parent.name
        for path in manifests
        if path.parent.parent.parent.name == "media"
        and path.name == f"{path.parent.parent.name}-verify-media.configmap.jsonnet"
    }
    if missing := MEDIA - (verified & owned):
        raise SourceError(f"Missing media verifier: {sorted(missing)}")
    if stale := EXTERNAL.keys() - used:
        raise SourceError(f"Unused external input contracts: {sorted(stale)}")
