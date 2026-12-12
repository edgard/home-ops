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
    paths = ("argocd/namespaces", "argocd/projects", "argocd/appsets")
    sources = root_spec.get("sources", [])
    require(
        root_spec["destination"] == {"server": server, "namespace": "argocd"},
        "Root destination",
    )
    require(
        isinstance(sources, list)
        and len(sources) == len(paths)
        and all(
            {"repoURL": repo, "targetRevision": git["revision"], "path": path}
            in sources
            for path in paths
        ),
        "Root Application sources (namespaces, projects, appsets)",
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

    patch = spec["templatePatch"]
    for crds in (False, True):
        sources = patch_sources(patch, crds, rules=False)
        require(
            patch_sources(patch, crds, rules=True) == sources,
            "ApplicationSet ignoreDifferences changed sources",
        )
        chart, values, app, *extra = sources
        helm = {
            "valueFiles": ['{{printf "$values/%s/values.yaml" .path.path | quote}}']
        }
        if crds:
            helm["skipCrds"] = True
        require(
            chart.get("helm") == helm,
            "ApplicationSet Helm valueFiles, overrides or skipCrds",
        )
        require(
            chart
            == {
                "repoURL": "{{.chart.repo | quote}}",
                "targetRevision": "{{.chart.version | quote}}",
                "chart": '{{dig "chart" "name" "" . | quote}}',
                "path": '{{dig "chart" "path" "" . | quote}}',
                "helm": helm,
            },
            "ApplicationSet chart source",
        )
        if extra:
            require(
                extra[0]
                == {
                    "repoURL": "{{.repo | quote}}",
                    "targetRevision": "{{.version | quote}}",
                    "path": "{{.path | quote}}",
                    "directory": {"recurse": True, "include": "{{.include | quote}}"},
                },
                "ApplicationSet CRD source",
            )
        checkout = {
            "repoURL": "{{.values.repoURL | quote}}",
            "targetRevision": "{{.values.revision | quote}}",
        }
        require(values == {**checkout, "ref": "values"}, "ApplicationSet values source")
        directory = app.get("directory", {})
        include = directory.get("include", "")
        require(
            app
            == {**checkout, "path": "{{.path.path | quote}}", "directory": directory}
            and set(directory) == {"include", "recurse"}
            and directory["recurse"] is True
            and include.startswith("{")
            and include.endswith("}")
            and sorted(include[1:-1].split(","))
            == sorted("manifests/*" + suffix for suffix in SUFFIXES),
            error,
        )


def patch_sources(patch, crds, rules):
    """Expand only the supported control blocks and keep Go expressions distinct from literals."""
    error = "ApplicationSet templatePatch sources or ignoreDifferences"
    conditions = set()

    def branch(match):
        condition, body = match.groups()
        condition = " ".join(condition.split())
        require(condition not in conditions, error)
        conditions.add(condition)
        if condition == 'with dig "ignoreDifferences" (list) .':
            require(
                re.fullmatch(
                    r"\s*ignoreDifferences:\s*{{\s*\.\s*\|\s*toJson\s*}}\s*", body
                ),
                error,
            )
            return body if rules else ""
        if condition == 'if hasKey . "crdSource"':
            require(body.strip().startswith("skipCrds:"), "ApplicationSet CRD switch")
        else:
            require(
                condition == 'with dig "crdSource" (dict) .'
                and body.lstrip().startswith("-"),
                "ApplicationSet CRD scope",
            )
        return body if crds else ""

    def separator(match):
        if match[0].startswith('"'):
            return match[0]
        return " | " if "|" in match[0] else " "

    def expression(match):
        # Replace separators only. Unmatched quotes and unknown tokens must survive.
        value = re.sub(r'"[^"]*"|\s*\|\s*|\s+', separator, match[1])
        return json.dumps("{{" + value + "}}")

    body = re.sub(
        r"{{(?:-\s)?\s*((?:if|with)\s+[^{}]+)}}(.*?){{(?:-\s)?\s*end\s*}}",
        branch,
        patch,
        flags=re.S,
    )
    require(len(conditions) == 3, error)  # skipCrds, CRD source and ignoreDifferences
    try:
        doc = yaml.safe_load(re.sub(r"{{\s*([^{}]+?)\s*}}", expression, body))
        sources = doc["spec"]["sources"]
    except yaml.YAMLError, KeyError, TypeError:
        raise SourceError(error) from None
    expected = {"sources": sources}
    if rules:
        expected["ignoreDifferences"] = "{{. | toJson}}"
    require(doc == {"spec": expected} and len(sources) == 3 + crds, error)
    return sources
