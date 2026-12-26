"""Render app-owned appdata claims with the same names and values Argo uses."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

WORKSTATION = {
    "hermes-root": ("128Gi", "/var/mnt/hermes/root"),
    "hermes-projects": ("512Gi", "/var/mnt/dpool/hermes-projects/volume"),
}
STATIC = {("media", "media"), ("backup-system", "backup-store")} | {
    ("workstations", name) for name in WORKSTATION
}


def workstation_claim(name):
    return {
        "storageClassName": "",
        "volumeName": name,
        "accessModes": ["ReadWriteOnce"],
        "volumeMode": "Filesystem",
        "resources": {"requests": {"storage": WORKSTATION[name][0]}},
    }


def managed_claims(documents, namespace=None):
    for doc in documents:
        if not doc:
            continue
        if doc.get("kind") == "StatefulSet" and doc["spec"].get("volumeClaimTemplates"):
            raise ValueError(f"unsupported claim templates: {doc['metadata']['name']}")
        if doc.get("kind") != "PersistentVolumeClaim":
            continue
        meta, spec = doc["metadata"], doc["spec"]
        ns = meta.get("namespace", namespace)
        key = ns, meta["name"]
        if not ns or (namespace and ns != namespace):
            raise ValueError(f"unexpected claim namespace: {key}")
        if ns == "workstations" and key in STATIC:
            if namespace is not None or spec != workstation_claim(key[1]):
                raise ValueError(f"unexpected workstation binding: {key}")
            continue
        if (
            namespace is None
            and key in STATIC
            and spec.get("storageClassName") == ""
            and spec.get("volumeName") == key[1]
        ):
            continue
        if (
            key in STATIC
            or spec.get("storageClassName", "zfs-appdata") != "zfs-appdata"
            or spec.get("accessModes") != ["ReadWriteOnce"]
            or spec.get("volumeMode", "Filesystem") != "Filesystem"
            or any(
                spec.get(k)
                for k in (
                    "dataSource",
                    "dataSourceRef",
                    "selector",
                    "volumeName",
                    "volumeAttributesClassName",
                )
            )
        ):
            raise ValueError(f"unexpected claim binding: {key}")
        yield doc | {
            "metadata": meta | {"namespace": ns},
            "spec": spec | {"storageClassName": "zfs-appdata"},
        }


def render_claims(root, rendered_apps=None):
    claims = []
    for path in sorted(root.glob("apps/*/*/manifests/*")):
        if path.suffix in {".yaml", ".yml"}:
            claims.extend(managed_claims(yaml.safe_load_all(path.read_text())))
    with tempfile.TemporaryDirectory(prefix="home-ops-claims-") as cache:
        charts = {}
        for metadata in sorted(root.glob("apps/*/*/app.yaml")):
            app = metadata.parent
            values_file = app / "values.yaml"
            values = yaml.safe_load(values_file.read_text())
            persistence = values.get("persistence") or {}
            if not any(
                isinstance(volume, dict)
                and volume.get("type") == "persistentVolumeClaim"
                and not volume.get("existingClaim")
                and volume.get("enabled", True)
                for volume in persistence.values()
            ):
                continue
            chart = yaml.safe_load(metadata.read_text())["chart"]
            namespace = app.parent.name
            url, version = chart["repo"], str(chart["version"])
            if not url.startswith("oci://") or not url.endswith("/app-template"):
                raise ValueError(
                    f"unsupported appdata chart for {namespace}/{app.name}"
                )
            if rendered_apps is not None:
                docs = rendered_apps[namespace, app.name]
            else:
                docs = render_chart(app, namespace, url, version, charts, cache)
            owned = list(managed_claims(docs, namespace))
            if not owned:
                raise ValueError(
                    f"no appdata claim rendered for {namespace}/{app.name}"
                )
            claims.extend(owned)
    seen = set()
    for claim in claims:
        key = claim["metadata"]["namespace"], claim["metadata"]["name"]
        if key in seen:
            raise ValueError(f"duplicate claim: {key}")
        seen.add(key)
    if not claims:
        raise ValueError("missing appdata claims")
    return claims


def render_chart(app, namespace, url, version, charts, cache):
    if (url, version) not in charts:
        directory = Path(cache) / str(len(charts))
        directory.mkdir()
        subprocess.run(
            [
                "helm",
                "pull",
                url,
                "--version",
                version,
                "--destination",
                str(directory),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        (charts[url, version],) = directory.glob("*.tgz")
    rendered = subprocess.check_output(
        [
            "helm",
            "template",
            app.name,
            str(charts[url, version]),
            "--namespace",
            namespace,
            "--values",
            str(app / "values.yaml"),
        ],
        text=True,
    )
    return yaml.safe_load_all(rendered)


if __name__ == "__main__":
    print(json.dumps(render_claims(Path(sys.argv[1]))))
