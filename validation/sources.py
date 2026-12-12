"""Read authoritative sources without policy-specific inventories."""

import re
from dataclasses import dataclass
from pathlib import Path

import yaml


class KubernetesLoader(yaml.SafeLoader):
    """Safe Kubernetes YAML, including an unquoted '=' chart scalar."""


KubernetesLoader.add_constructor(
    "tag:yaml.org,2002:value", KubernetesLoader.construct_scalar
)


class SourceError(ValueError):
    """An input error safe to display without YAML excerpts."""


def read_yaml(path, multiple=False):
    path = Path(path)
    try:
        documents = list(yaml.load_all(path.read_text(), Loader=KubernetesLoader))
    except yaml.YAMLError:
        raise SourceError(f"invalid YAML: {path}") from None
    if multiple:
        return [document for document in documents if document is not None]
    assert len(documents) == 1 and documents[0] is not None, (
        f"empty or multiple documents: {path}"
    )
    return documents[0]


@dataclass(frozen=True)
class Application:
    path: Path
    metadata: dict
    values: dict

    @property
    def name(self):
        return self.path.name

    @property
    def category(self):
        return self.path.parent.name


def applications(root):
    paths = sorted(path for path in (Path(root) / "apps").glob("*/*") if path.is_dir())
    for shared in [p for p in paths if p.name == "scripts"]:
        if shared.is_symlink() or any(
            not f.is_file() or f.is_symlink() or f.suffix != ".sh"
            for f in shared.iterdir()
        ):
            raise SourceError(f"Only shared scripts are allowed in {shared}")
        paths.remove(shared)
    assert paths, f"no applications discovered: {root}"
    result = []
    for path in paths:
        if path.is_symlink() or path.parent.is_symlink():
            raise SourceError(f"Unexpected application link: {path}")
        for name in ("app.yaml", "values.yaml"):
            assert (path / name).is_file() and not (path / name).is_symlink(), (
                f"missing or linked {path / name}"
            )
        metadata, values = (
            read_yaml(path / name) for name in ("app.yaml", "values.yaml")
        )
        assert isinstance(metadata, dict) and isinstance(values, dict), (
            f"invalid application: {path}"
        )
        result.append(Application(path, metadata, values))
    return result


SUFFIXES = (".yaml", ".yml", ".configmap.jsonnet")


@dataclass(frozen=True)
class Manifests:
    yaml: list[Path]
    configmaps: list[Path]


def manifests(root, apps):
    argo = root / "argocd"
    files = sorted(
        p for p in argo.rglob("*") if p.is_file() and p.suffix in SUFFIXES[:2]
    )
    if not files:
        raise SourceError("Missing Argo CD manifests")
    maps = []
    for app in apps:
        folder = app.path / "manifests"
        if folder.is_symlink():
            raise SourceError(f"Unexpected link: {folder}")
        if not folder.exists():
            continue
        for path in sorted(folder.iterdir()):
            if (
                path.is_symlink()
                or not path.is_file()
                or not path.name.endswith(SUFFIXES)
            ):
                raise SourceError(f"Unsupported manifest: {path}")
            if path.suffix == ".jsonnet":
                if any(path.with_suffix(s).exists() for s in SUFFIXES[:2]):
                    raise SourceError(f"Duplicate YAML producer for {path}")
                maps.append(path)
            else:
                files.append(path)
    if stray := set((root / "apps").rglob("*.jsonnet")).difference(maps):
        raise SourceError(f"Unsupported manifest: {min(stray)}")
    return Manifests(files, maps)


def check_selection(root):
    """Check the supported ApplicationSet shape, independently of today's files."""
    spec = read_yaml(root / "argocd/appsets/apps.appset.yaml")["spec"]
    error = "ApplicationSet and manifest discovery disagree"
    assert spec["goTemplate"] is True and len(spec["generators"]) == 1, error
    generator = spec["generators"][0]
    assert set(generator) == {"git"}, error
    git = generator["git"]
    assert set(git) == {"repoURL", "revision", "files", "values"}, error
    assert git["files"] == [{"path": "apps/*/*/app.yaml"}], error
    assert git["values"] == {"repoURL": git["repoURL"], "revision": git["revision"]}, (
        error
    )
    # Substitute only known control blocks. Preserve scalar expressions as
    # opaque tokens so another source's include cannot satisfy this check.
    patch = spec["templatePatch"]
    for crds in (False, True):

        def branch(match):
            condition, body = match.groups()
            condition = " ".join(condition.split())
            if condition == 'with dig "ignoreDifferences" (list) .':
                return body
            assert condition in (
                'if hasKey . "crdSource"',
                'with dig "crdSource" (dict) .',
            ), error
            return body if crds else ""

        body = re.sub(
            r"{{-?\s*((?:if|with)\s+[^{}]+)}}(.*?){{-?\s*end\s*}}",
            branch,
            patch,
            flags=re.S,
        )
        body = re.sub(
            r"{{\s*([^{}]+?)\s*}}", lambda m: "'" + re.sub(r"\s+", "", m[1]) + "'", body
        )
        try:
            sources = yaml.safe_load(body)["spec"]["sources"]
        except yaml.YAMLError, KeyError, TypeError:
            raise SourceError(error) from None
        assert len(sources) == 3 + crds, error
        chart, values, app, *extra = sources
        assert (
            "helm" in chart and values.get("ref") == "values" and "path" not in values
        ), error
        assert chart["helm"].get("skipCrds", False) is crds, error
        if extra:
            assert extra[0]["path"] == ".path|quote" and extra[0]["directory"] == {
                "recurse": True,
                "include": ".include|quote",
            }, error
        assert "directory" not in chart and "directory" not in values, error
        directory = app["directory"]
        assert app == {
            "repoURL": ".values.repoURL|quote",
            "targetRevision": ".values.revision|quote",
            "path": ".path.path|quote",
            "directory": directory,
        }, error
        include = directory["include"]
        assert (
            set(directory) == {"include", "recurse"} and directory["recurse"] is True
        ), error
        assert include.startswith("{") and include.endswith("}"), error
        assert sorted(include[1:-1].split(",")) == sorted(
            "manifests/*" + s for s in SUFFIXES
        ), error
