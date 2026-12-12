"""Read authoritative sources without policy-specific inventories."""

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
        for name in ("app.yaml", "values.yaml"):
            assert (path / name).is_file(), f"missing {path / name}"
        metadata, values = (
            read_yaml(path / name) for name in ("app.yaml", "values.yaml")
        )
        assert isinstance(metadata, dict) and isinstance(values, dict), (
            f"invalid application: {path}"
        )
        result.append(Application(path, metadata, values))
    return result


def manifest_paths(root):
    root = Path(root)
    argo = root / "argocd"
    assert argo.is_dir(), "missing Argo CD source directory"
    argo_paths = sorted(
        path
        for path in argo.rglob("*")
        if path.is_file() and path.suffix in {".yaml", ".yml"}
    )
    assert argo_paths, "missing Argo CD manifests"
    # Dropping an extension would cause Argo's automatic pruning to delete
    # resources that still pass local validation.
    patch = read_yaml(argo / "appsets/apps.appset.yaml")["spec"]["templatePatch"]
    if (
        'include: "{manifests/*.yaml,manifests/*.yml,manifests/*.configmap.jsonnet}"'
        not in patch
    ):
        raise SourceError("ApplicationSet and manifest discovery disagree")
    for manifest in (root / "apps").glob("*/*/manifests/*"):
        if manifest.is_dir() or manifest.is_symlink():
            raise SourceError(f"Expected a direct manifest file: {manifest}")
    paths = argo_paths + sorted(
        path
        for suffix in ("yaml", "yml")
        for path in (root / "apps").glob(f"*/*/manifests/*.{suffix}")
    )
    assert paths, f"no manifests discovered: {root}"
    assert len(paths) == len(set(paths)), "duplicate manifest discovery"
    return paths
