"""Prove the two Forgejo applications are withdrawn in the private Git export."""

import os
import re
import runpy
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from validation import configmaps, inputs, sources
from validation.helm import render_chart
from validation.sources import require

forgejo = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "filter_plugins/forgejo.py")
)

SERVER = "forgejo"
RUNNER = "forgejo-runner"
CHART = "oci://ghcr.io/bjw-s-labs/helm/app-template"
MAIL = "forgejo-mail-credentials"
FIELDS = {
    "forgejo-credentials": {
        k: f"forgejo_{k.lower()}/value"
        for k in "SECRET_KEY INTERNAL_TOKEN JWT_SECRET LFS_JWT_SECRET ACTIONS_ID_TOKEN_KEY INSTALLATION_ID".split()
    },
    "forgejo-runner-credentials": {
        k: f"forgejo_runner_{k}/value" for k in ("uuid", "token")
    },
    MAIL: {k: f"forgejo_mail/{k}" for k in ("login", "from", "password")},
}


class UniqueLoader(sources.KubernetesLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep)
        require(len(node.value) == len(result), "ambiguous YAML keys")
        return result


def check_credentials(doc, name):
    spec = doc["spec"]
    expected = [
        {"secretKey": key, "remoteRef": {"key": ref}}
        for key, ref in FIELDS[name].items()
    ]
    require(
        set(spec) <= {"refreshInterval", "secretStoreRef", "target", "data"}
        and spec["secretStoreRef"]
        == {"name": "onepassword-store", "kind": "ClusterSecretStore"}
        and spec["target"] == {"name": name, "creationPolicy": "Owner"}
        and len(spec["data"]) == len(expected)
        and all(field in spec["data"] for field in expected),
        f"{name} mapping changed",
    )


def check_switches(server, runner):
    main = server["controllers"]["main"]
    env = main["containers"]["app"]["env"]
    require(
        main["enabled"] is False
        and server["service"]["main"]["enabled"] is False
        and server["route"]["main"]["enabled"] is False
        and server["persistence"]["mail"]["enabled"] is False
        and env["FORGEJO_MAIL_ENABLED"] == "false"
        and env["MODE"]
        == {"valueFrom": {"configMapKeyRef": {"name": "forgejo-mode", "key": "mode"}}}
        and server["configMaps"]["mode"]["data"]["mode"] == "private"
        and server["persistence"]["data"]["existingClaim"] == SERVER
        and server["persistence"]["keys"]["name"] == "forgejo-credentials",
        "expected private mode with server, Service, HTTP route and both mail switches off",
    )
    require(
        runner["controllers"]["main"]["enabled"] is False
        and runner["persistence"]["credentials"]["name"] == "forgejo-runner-credentials"
        and all(
            volume["enabled"] is False for volume in runner["persistence"].values()
        ),
        "withdraw the runner and its mounts",
    )


def documents(text):
    return [d for d in yaml.load_all(text, Loader=UniqueLoader) if d is not None]


def check_resources(name, rendered, raw):
    # A held chart emits just its configuration. Reject extra objects of
    # any name, including alternate routes and claimless controllers.
    mode = "forgejo-mode" if name == SERVER else RUNNER
    scripts = "forgejo-bootstrap" if name == SERVER else "forgejo-runner-scripts"
    secret = name + "-credentials"
    expected = {
        ("v1", "ConfigMap", mode),
        ("v1", "ConfigMap", scripts),
        ("external-secrets.io/v1", "ExternalSecret", secret),
    }
    if name == SERVER:
        expected.add(("v1", "PersistentVolumeClaim", SERVER))
        if any(d["metadata"]["name"] == MAIL for d in raw):
            expected.add(("external-secrets.io/v1", "ExternalSecret", MAIL))

    error = f"unexpected or missing held {name} resource"
    require(len(rendered) == 1 and rendered[0]["metadata"]["name"] == mode, error)
    for doc in rendered + raw:
        meta = doc["metadata"]
        identity = doc["apiVersion"], doc["kind"], meta["name"]
        require(
            identity in expected
            and meta["namespace"] == "selfhosted"
            and "argocd.argoproj.io/hook" not in meta.get("annotations", {}),
            error,
        )
        expected.remove(identity)
        if doc["kind"] == "ExternalSecret":
            check_credentials(doc, meta["name"])
    require(not expected, error)
    if name == SERVER:
        require(rendered[0]["data"] == {"mode": "private"}, "expected private mode")


def check_sibling(name, rendered, raw):
    error = f"cannot exclude Forgejo access in selfhosted/{name}"
    require(rendered, error)
    for doc in rendered + raw:
        kind, meta = doc["kind"], doc["metadata"]
        require(
            meta.get("namespace", "selfhosted") == "selfhosted"
            and not meta["name"].startswith("forgejo"),
            error,
        )
        if kind == "ExternalSecret":
            # A sibling could deliver the same registration under another name.
            target, *_ = inputs.delivery(doc)
            require(
                not target.startswith("forgejo")
                and all(
                    not field["remoteRef"]["key"].startswith("forgejo_runner_")
                    for field in doc["spec"]["data"]
                ),
                error,
            )
        elif kind in {
            "ConfigMap",
            "Service",
            "ServiceAccount",
            "HTTPRoute",
            "PersistentVolumeClaim",
        }:
            require(not forgejo["references_registration"](doc), error)
        else:
            # Reject unknown producers (including Lists) and inspect templates
            # even for suspended jobs, zero replicas or a supplied terminal status.
            require(
                inputs.pod_spec(doc) is not None
                and not forgejo["template_conflict"](doc),
                error,
            )


def check_hold(root, work):
    for path in ("argocd/root.app.yaml", "argocd/appsets/apps.appset.yaml"):
        yaml.load((root / path).read_text(), Loader=UniqueLoader)
    sources.check_selection(root)
    apps = sources.applications(root)
    inventory = sources.manifests(root, apps)
    selected = {app.name: app for app in apps if app.name in (SERVER, RUNNER)}
    require(
        len({app.name for app in apps}) == len(apps)
        and set(selected) == {SERVER, RUNNER}
        and all(app.category == "selfhosted" for app in selected.values()),
        "missing or ambiguous Forgejo applications",
    )
    version = sources.read_yaml(
        root
        / "apps/platform-system/tuppr/manifests/tuppr-kubernetes.kubernetesupgrade.yaml"
    )["spec"]["kubernetes"]["version"]

    def run(args, label, attempts=1):
        return subprocess.check_output(
            args,
            cwd=work,
            text=True,
            timeout=60,
            stderr=subprocess.DEVNULL,
            env={"PATH": os.environ["PATH"], "HOME": str(work), "TMPDIR": str(work)},
        )

    held_pins = {app.metadata["chart"]["version"] for app in selected.values()}
    charts = {}
    for app in apps:
        if app.category != "selfhosted":
            continue
        name = app.name
        pin = app.metadata["chart"]["version"]
        require(
            re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", pin)
            and pin in held_pins
            and app.metadata == {"chart": {"repo": CHART, "path": ".", "version": pin}},
            f"{name} requires a held app-template chart pin",
        )
        for path in ("app.yaml", "values.yaml"):
            yaml.load((app.path / path).read_text(), Loader=UniqueLoader)
        text = render_chart(app, charts, work, version, run)
        folder = app.path / "manifests"
        maps = [p for p in inventory.configmaps if p.parent == folder]
        paths = [p for p in inventory.yaml if p.parent == folder]
        paths += configmaps.render(root, maps, work)
        raw = [doc for path in paths for doc in documents(path.read_text())]
        check = check_resources if name in selected else check_sibling
        check(name, documents(text), raw)
    # Disabled controllers hide these inputs from Helm's output.
    check_switches(selected[SERVER].values, selected[RUNNER].values)


if __name__ == "__main__":
    try:
        with TemporaryDirectory() as work:
            check_hold(Path(sys.argv[1]), Path(work))
    except sources.SourceError as error:
        sys.exit(f"Forgejo recovery hold failed: {error}")
    except Exception:
        # Never pass parser excerpts, Helm output or credential inputs to Ansible.
        sys.exit(
            "Cannot prove Forgejo recovery holds. Check the pinned renders and committed manifests."
        )
