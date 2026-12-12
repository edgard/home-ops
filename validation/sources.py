"""Read authoritative sources without policy-specific inventories."""

import json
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


def require(condition, message):
    """Enforce input contracts even when Python runs with optimization."""
    if not condition:
        raise SourceError(message)


def read_yaml(path, multiple=False):
    path = Path(path)
    try:
        documents = list(yaml.load_all(path.read_text(), Loader=KubernetesLoader))
    except yaml.YAMLError:
        raise SourceError(f"invalid YAML: {path}") from None
    if multiple:
        return [document for document in documents if document is not None]
    require(
        len(documents) == 1 and documents[0] is not None,
        f"empty or multiple documents: {path}",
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
    result = []
    for path in sorted((Path(root) / "apps").glob("*/*")):
        if not path.is_dir():
            continue
        if path.is_symlink() or path.parent.is_symlink():
            raise SourceError(f"Unexpected application link: {path}")
        if path.name == "scripts":
            if any(
                not f.is_file() or f.is_symlink() or f.suffix != ".sh"
                for f in path.iterdir()
            ):
                raise SourceError(f"Only shared scripts are allowed in {path}")
            continue
        files = (path / "app.yaml", path / "values.yaml")
        for file in files:
            require(
                file.is_file() and not file.is_symlink(), f"missing or linked {file}"
            )
        app = Application(path, *map(read_yaml, files))
        require(
            isinstance(app.metadata, dict) and isinstance(app.values, dict),
            f"invalid application: {path}",
        )
        result.append(app)
    require(result, f"no applications discovered: {root}")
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
    root_spec = read_yaml(root / "argocd/root.app.yaml")["spec"]
    repo = "https://github.com/edgard/home-ops.git"
    server = "https://kubernetes.default.svc"
    git = {"repoURL": repo, "revision": "master"}
    appsets = {"repoURL": repo, "targetRevision": "master", "path": "argocd/appsets"}
    require(
        root_spec["destination"] == {"server": server, "namespace": "argocd"},
        "Root destination",
    )
    require(
        [s for s in root_spec["sources"] if s.get("path") == "argocd/appsets"]
        == [appsets],
        "Root ApplicationSet source",
    )
    require(
        spec["goTemplate"] is True
        and spec["generators"]
        == [{"git": {**git, "files": [{"path": "apps/*/*/app.yaml"}], "values": git}}],
        "ApplicationSet Git generator",
    )
    template = spec["template"]
    destination = template["spec"]["destination"]
    require(
        re.fullmatch(
            r"{{\s*\.path\.basenameNormalized\s*}}", template["metadata"]["name"]
        ),
        "ApplicationSet release name",
    )
    require(
        set(template["spec"]) <= {"project", "destination", "syncPolicy"}
        and set(destination) == {"server", "namespace"}
        and destination["server"] == server
        and all(
            re.fullmatch(r"{{\s*index\s+\.path\.segments\s+1\s*}}", field)
            for field in (template["spec"]["project"], destination["namespace"])
        ),
        "ApplicationSet project or destination",
    )

    def expression(match):
        # Normalize Go separators without changing spaces inside string literals.
        tokens = re.findall(r'"[^"]*"|[^\s"|]+|[|]', match[1])
        return json.dumps(" ".join(tokens))

    # Substitute only known control blocks. Preserve scalar expressions as
    # opaque tokens so another source's include cannot satisfy this check.
    patch = spec["templatePatch"]
    for crds in (False, True):

        def branch(match):
            condition, body = match.groups()
            condition = " ".join(condition.split())
            if condition == 'with dig "ignoreDifferences" (list) .':
                require(
                    re.fullmatch(
                        r"\s*ignoreDifferences:\s*{{\s*\.\s*\|\s*toJson\s*}}\s*", body
                    ),
                    error,
                )
                return ""
            if condition == 'if hasKey . "crdSource"':
                require(
                    body.strip().startswith("skipCrds:"), "ApplicationSet CRD switch"
                )
            else:
                require(
                    condition == 'with dig "crdSource" (dict) .'
                    and body.lstrip().startswith("-"),
                    "ApplicationSet CRD scope",
                )
            return body if crds else ""

        body = re.sub(
            r"{{-?\s*((?:if|with)\s+[^{}]+)}}(.*?){{-?\s*end\s*}}",
            branch,
            patch,
            flags=re.S,
        )
        body = re.sub(r"{{\s*([^{}]+?)\s*}}", expression, body)
        try:
            patch_doc = yaml.safe_load(body)
            sources = patch_doc["spec"]["sources"]
            require(patch_doc == {"spec": {"sources": sources}}, error)
        except yaml.YAMLError, KeyError, TypeError:
            raise SourceError(error) from None
        require(len(sources) == 3 + crds, error)
        chart, values, app, *extra = sources
        helm = {"valueFiles": ['printf "$values/%s/values.yaml" .path.path | quote']}
        if crds:
            helm["skipCrds"] = True
        require(
            chart.get("helm") == helm,
            "ApplicationSet Helm valueFiles, overrides or skipCrds",
        )
        require(
            chart
            == {
                "repoURL": ".chart.repo | quote",
                "targetRevision": ".chart.version | quote",
                "chart": 'dig "chart" "name" "" . | quote',
                "path": 'dig "chart" "path" "" . | quote',
                "helm": helm,
            },
            "ApplicationSet chart source",
        )
        if extra:
            require(
                extra[0]
                == {
                    "repoURL": ".repo | quote",
                    "targetRevision": ".version | quote",
                    "path": ".path | quote",
                    "directory": {"recurse": True, "include": ".include | quote"},
                },
                "ApplicationSet CRD source",
            )
        checkout = {
            "repoURL": ".values.repoURL | quote",
            "targetRevision": ".values.revision | quote",
        }
        require(values == {**checkout, "ref": "values"}, "ApplicationSet values source")
        directory = app["directory"]
        require(
            app
            == {
                **checkout,
                "path": ".path.path | quote",
                "directory": directory,
            },
            error,
        )
        include = directory["include"]
        require(
            set(directory) == {"include", "recurse"} and directory["recurse"] is True,
            error,
        )
        require(include.startswith("{") and include.endswith("}"), error)
        require(
            sorted(include[1:-1].split(","))
            == sorted("manifests/*" + s for s in SUFFIXES),
            error,
        )
