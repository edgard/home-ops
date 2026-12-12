"""Validate literal ConfigMap imports and run Argo's Jsonnet engine offline."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from validation.sources import SourceError

ENGINE = Path(sys.executable).with_name("jsonnet")
VERSION = "v0.22.0"
# Only JSON objects with literal importstr values are accepted. Consume complete
# quoted strings first so import-like text within a string cannot become code.
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|importstr\s+"([a-zA-Z0-9_./-]+)"')


def render(root, paths, output):
    if not paths:
        return []
    try:
        version = subprocess.check_output(
            [ENGINE, "--version"], timeout=5, stderr=subprocess.DEVNULL, text=True
        )
    except OSError, subprocess.SubprocessError:
        version = ""
    if (
        version.strip()
        != f"Jsonnet commandline interpreter (Go implementation) {VERSION}"
    ):
        raise SourceError(f"Run task deps:jsonnet to install go-jsonnet {VERSION}")
    tracked = None
    if (root / ".git").exists():
        tracked = set(
            subprocess.check_output(["git", "ls-files", "-z", "apps"], cwd=root)
            .decode()
            .split("\0")
        )
    results = []
    for path in paths:
        try:
            with TemporaryDirectory() as work:
                doc = evaluate(root, path, tracked, Path(work))
        except (
            ValueError,
            TypeError,
            KeyError,
            OSError,
            subprocess.SubprocessError,
            AttributeError,
            RecursionError,
        ):
            raise SourceError(f"{path}: invalid ConfigMap or file import") from None
        target = output / path.relative_to(root).with_suffix(".json")
        target.parent.mkdir(parents=True, exist_ok=True)
        # Keep non-BMP text intact for Kubernetes' YAML-to-JSON decoder.
        target.write_text(json.dumps(doc, ensure_ascii=False))
        results.append(target)
    return results


def evaluate(root, path, tracked, work):
    app = path.parent.parent

    def stage(p):
        relative = p.relative_to(root)
        if (
            p.resolve() != p
            or not p.is_file()
            or (tracked is not None and str(relative) not in tracked)
        ):
            raise ValueError
        copy = work / relative
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(p.read_bytes())
        return copy

    manifest = stage(path)
    inputs = {}

    def capture(match):
        if not (source := match[1]):
            return match[0]
        p = Path(os.path.abspath(path.parent / source))
        if p.parent not in (
            app / "config",
            app / "scripts",
            app / "dashboards",
            app / "alerting",
            app.parent / "scripts",
        ):
            raise ValueError
        text = stage(p).read_bytes().decode()
        if "\0" in text:
            raise ValueError
        inputs[source] = text
        return json.dumps(source)

    raw = manifest.read_text()
    spec = json.loads(TOKEN.sub(capture, raw))
    meta = spec["metadata"]
    if (
        spec["apiVersion"] != "v1"
        or spec["kind"] != "ConfigMap"
        or set(spec) != {"apiVersion", "kind", "metadata", "data"}
        or meta["namespace"] != app.parent.name
        or path.name != meta["name"] + ".configmap.jsonnet"
        or not inputs
        or set(spec["data"].values()) != inputs.keys()
    ):
        raise ValueError
    actual = json.loads(
        subprocess.check_output(
            [ENGINE, manifest], cwd=work, env={}, timeout=10, stderr=subprocess.DEVNULL
        )
    )
    if actual != spec | {
        "data": {key: inputs[source] for key, source in spec["data"].items()}
    }:
        raise ValueError
    return actual


def manifests(root):
    paths = sorted((root / "apps").rglob("*.jsonnet"))
    for path in paths:
        if (
            len(path.relative_to(root).parts) != 5
            or path.parent.name != "manifests"
            or not path.name.endswith(".configmap.jsonnet")
            or not (path.parent.parent / "app.yaml").is_file()
        ):
            raise SourceError(f"Unsupported manifest: {path}")
        if any(path.with_suffix(suffix).exists() for suffix in (".yaml", ".yml")):
            raise SourceError(f"Duplicate YAML producer for {path}")
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recovery", choices=["backup-store", "velero"])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if not args.recovery:
        if args.output:
            parser.error("--output requires --recovery")
        with TemporaryDirectory() as work:
            render(root, manifests(root), Path(work))
        return
    if not args.output or args.output.exists():
        parser.error("choose a new private output directory")
    expected = {
        "velero": {
            "velero-node-agent": {"config.json"},
            "velero-appdata-policy": {"policies.yaml"},
        },
        "backup-store": {
            "backup-store-scripts": {
                "identity",
                "mirror",
                "mount-check",
                "provision",
                "replicate",
                "snapshot",
                "bucket-policy.json",
            }
        },
    }[args.recovery]
    folder = root / "apps/backup-system" / args.recovery / "manifests"
    with TemporaryDirectory(dir=args.output.parent) as work:
        paths = render(
            root,
            [folder / (name + ".configmap.jsonnet") for name in expected],
            Path(work),
        )
        for path in paths:
            doc = json.loads(path.read_text())
            if set(doc["data"]) != expected[doc["metadata"]["name"]]:
                raise SourceError(f"{path.name}: unexpected recovery keys")
        args.output.mkdir(mode=0o700)
        for path in paths:
            path.rename(args.output / path.name)


if __name__ == "__main__":
    try:
        main()
    except SourceError as exc:
        sys.exit(str(exc))
