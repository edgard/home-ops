"""Render pinned charts in the caller's isolated validation workspace."""

from pathlib import Path

from validation.sources import require


def render_chart(app, charts, output, version, run):
    label = f"{app.category}/{app.name}"
    chart = app.metadata["chart"]
    repo, pin = chart["repo"], chart["version"]
    require(
        isinstance(repo, str) and isinstance(pin, str) and repo and pin,
        f"{label}: missing chart repository/version",
    )
    if repo.startswith("oci://"):
        require(
            chart.get("path") == "." and "name" not in chart,
            f"{label}: OCI chart path or name",
        )
    else:
        require(
            "path" not in chart and chart.get("name"),
            f"{label}: Helm chart path or name",
        )
    require(
        "crdSource" not in app.metadata or app.metadata["crdSource"],
        f"{label}: empty CRD source",
    )
    name = chart.get("name", repo.rsplit("/", 1)[-1])
    require(
        name and Path(name).name == name and name not in {".", ".."},
        f"{label}: invalid chart name",
    )
    key = (repo, name, pin)
    if key not in charts:
        directory = output / "charts" / str(len(charts))
        directory.mkdir(parents=True, exist_ok=True)
        pull = [
            "helm",
            "pull",
            repo if repo.startswith("oci://") else name,
            "--version",
            pin,
            "--untar",
            "--untardir",
            directory,
        ]
        if not repo.startswith("oci://"):
            pull += ["--repo", repo]
        run(pull, f"{label}: helm pull {name}@{pin}", attempts=4)
        charts[key] = directory / name
    crd_source = app.metadata.get("crdSource")
    text = run(
        [
            "helm",
            "template",
            app.name,
            charts[key],
            "--namespace",
            app.category,
            *([] if crd_source else ["--include-crds"]),
            "--values",
            app.path / "values.yaml",
            "--kube-version",
            version.removeprefix("v"),
            "--api-versions",
            "gateway.networking.k8s.io/v1/HTTPRoute",
        ],
        f"{label}: helm template ({app.path / 'values.yaml'})",
    )
    return text
