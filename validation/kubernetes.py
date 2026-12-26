"""Serial Helm, kubeconform and Pluto validation; no pytest or cluster access."""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from validation import configmaps
from validation.data import check_paperless, check_resources, check_velero_coverage
from validation.helm import render_chart
from validation.inputs import check_inputs
from validation.kubevirt import vm_schema
from validation.schemas import SchemaError, export
from validation.sources import (
    SourceError,
    applications,
    check_selection,
    manifests,
    read_yaml,
    require,
)


def validate(root):
    apps = applications(root)
    check_selection(root)
    inventory = manifests(root, apps)
    require(len({app.name for app in apps}) == len(apps), "duplicate application names")
    version = read_yaml(
        root
        / "apps/platform-system/tuppr/manifests/tuppr-kubernetes.kubernetesupgrade.yaml"
    )["spec"]["kubernetes"]["version"]
    require(isinstance(version, str) and version, "missing Kubernetes target")
    with TemporaryDirectory(prefix="home-ops-validation-") as temporary:
        output = Path(temporary)
        sources = inventory.yaml + configmaps.render(
            root, inventory.configmaps, output / "configmaps"
        )
        inputs = []
        for path in sources:
            folder = path.parent.parent
            owner = (
                (folder.parent.name, folder.name)
                if path.parent.name == "manifests"
                else (None, None)
            )
            inputs.extend((*owner, doc) for doc in read_yaml(path, multiple=True))
        raw_documents = [doc for _, _, doc in inputs]
        check_resources(raw_documents)
        env = {
            key: os.environ[key]
            for key in ("PATH", "TMPDIR", "TEMP", "TMP", "LANG", "LC_ALL", "LC_CTYPE")
            if key in os.environ
        }
        env["HOME"] = str(output)
        for name, directory in {
            "HELM_CONFIG_HOME": "helm/config",
            "HELM_CACHE_HOME": "helm/cache",
            "HELM_DATA_HOME": "helm/data",
            "HELM_CONTENT_CACHE": "helm/cache/content",
        }.items():
            path = output / directory
            path.mkdir(parents=True, exist_ok=True)
            env[name] = str(path)
        env.update(
            HELM_REPOSITORY_CONFIG=str(output / "helm/config/repositories.yaml"),
            HELM_REPOSITORY_CACHE=str(output / "helm/cache/repository"),
            HELM_REGISTRY_CONFIG=str(output / "helm/config/registry/config.json"),
        )
        deadline = time.monotonic() + 900

        def run(args, label, attempts=1):
            for attempt in range(attempts):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RuntimeError(f"{label}: validation deadline exceeded")
                try:
                    result = subprocess.run(
                        [str(arg) for arg in args],
                        cwd=root,
                        env=env,
                        capture_output=True,
                        text=True,
                        timeout=min(300, remaining),
                    )
                except (OSError, subprocess.TimeoutExpired) as error:
                    raise RuntimeError(f"{label}: {type(error).__name__}") from None
                if result.returncode == 0:
                    return result.stdout
                if attempt + 1 < attempts:
                    time.sleep(3)
            # Tool output can contain configuration values, even on stderr.
            # Report resource identities and HTTP status codes, never payloads.
            hints = re.findall(
                r"(?:status code|HTTP[/\d.]*)[ :]+([45]\d\d)\b", result.stderr
            )
            if args[0] == "kubeconform":
                try:
                    for resource in json.loads(result.stdout).get("resources", []):
                        if resource.get("status") != "statusValid":
                            print(
                                f"{label}: {resource.get('filename')}: "
                                f"{resource.get('kind')}/{resource.get('name')}: "
                                f"{resource.get('status')}",
                                file=sys.stderr,
                            )
                except ValueError, AttributeError, TypeError:
                    pass
            detail = ", HTTP " + ",".join(sorted(set(hints))) if hints else ""
            raise RuntimeError(
                f"{label}: exit {result.returncode}{detail}; tool payload omitted"
            )

        charts, rendered = {}, []
        rendered_apps = {}
        for app in apps:
            label = f"{app.category}/{app.name}"
            print(f"Validating {label}", flush=True)
            text = render_chart(app, charts, output, version, run)
            crd_source = app.metadata.get("crdSource")
            if crd_source:
                checkout = output / "release-crds" / app.name
                run(
                    [
                        "git",
                        "clone",
                        "--depth",
                        "1",
                        "--filter=blob:none",
                        "--sparse",
                        "--branch",
                        crd_source["version"],
                        crd_source["repo"],
                        checkout,
                    ],
                    f"{label}: clone pinned CRD source",
                )
                run(
                    [
                        "git",
                        "-C",
                        checkout,
                        "sparse-checkout",
                        "set",
                        crd_source["path"],
                    ],
                    f"{label}: check out CRD directory",
                )
                paths = sorted(
                    (checkout / crd_source["path"]).glob(crd_source["include"])
                )
                require(paths, f"{label}: no release CRDs matched")
                for path in paths:
                    require(
                        read_yaml(path)["kind"] == "CustomResourceDefinition",
                        f"{label}: unexpected object in CRD source",
                    )
                    text += "\n---\n" + path.read_text()
            target = output / "rendered" / app.category / f"{app.name}.yaml"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
            documents = read_yaml(target, multiple=True)
            require(documents, f"{label}: no rendered resources")
            check_resources(documents)
            inputs.extend((app.category, app.name, doc) for doc in documents)
            if app.name == "paperless":
                check_paperless(app.values, documents)
            rendered.append(target)
            rendered_apps[app.category, app.name] = documents
        check_inputs(inputs, inventory.configmaps)
        check_velero_coverage(rendered_apps, raw_documents)
        export(
            output / "schemas", sources + rendered + [vm_schema(root, version, inputs)]
        )
        template = "{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json"
        schema_args = [
            "kubeconform",
            "-output",
            "json",
            "-kubernetes-version",
            version.removeprefix("v"),
            "-schema-location",
            str(output / "schemas") + "/" + template,
            "-schema-location",
            "default",
            "-schema-location",
            "https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/" + template,
        ]
        run(
            schema_args + ["-skip", "CustomResourceDefinition", *sources],
            "raw manifests: kubeconform",
        )
        run(
            schema_args + ["-skip", "CustomResourceDefinition", *rendered],
            "rendered manifests: kubeconform",
        )
        for directory in sorted(
            {path.parent for path in sources} | {output / "rendered"}
        ):
            run(
                [
                    "pluto",
                    "detect-files",
                    "-d",
                    directory,
                    "--target-versions",
                    f"k8s={version}",
                    "-o",
                    "wide",
                ],
                f"{directory}: pluto",
            )
        print(f"Validated {len(apps)} apps and {len(sources)} raw manifest files")


def main():
    try:
        validate(Path(__file__).resolve().parents[1])
    except (
        IndexError,
        StopIteration,
        RuntimeError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        OSError,
    ) as error:
        # KeyError/TypeError/OSError can embed source values; suppress their text.
        detail = (
            str(error)
            if isinstance(error, (RuntimeError, SourceError, SchemaError))
            else type(error).__name__
        )
        print(f"Kubernetes validation failed: {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
