"""Regenerate the Grafana rule inventories with python -m validation.alert_inventory."""

import argparse
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from validation.sources import applications, read_yaml

GRAFANA = Path("apps/platform-system/grafana")
ALERTS = GRAFANA / "alerting/rules.yaml"
SCRAPES = Path("apps/platform-system/victoria-metrics/config/scrape.yaml")
UPTIME_LABEL = "monitoring.edgard.org/uptime"


def scrape_targets(root, apps):
    configs = read_yaml(root / SCRAPES)["scrape_configs"]
    for config in configs:
        for static in config.get("static_configs", []):
            labels = static.get("labels", {})
            for address in static["targets"]:
                yield (
                    config["job_name"],
                    labels.get("instance", address),
                    labels.get("group", ""),
                )

    (discovery,) = (config for config in configs if config["job_name"] == "uptime-apps")
    namespaces = {
        namespace
        for source in discovery["kubernetes_sd_configs"]
        for namespace in source["namespaces"]["names"]
    }
    for app in apps:
        if app.category not in namespaces:
            continue
        if app.category == "argocd":
            services = [app.values["server"]["service"]]
        else:
            services = [
                service
                for service in app.values.get("service", {}).values()
                if service.get("enabled", True) and "http" in service.get("ports", {})
            ]
        for service in services:
            labels = service.get("labels", {})
            if labels.get(UPTIME_LABEL) == "true":
                yield (
                    "uptime",
                    labels.get("app.kubernetes.io/instance", app.name),
                    "apps",
                )


def generated_inventory(root, original):
    apps = applications(root)
    root_app = read_yaml(root / "argocd/root.app.yaml")["metadata"]["name"]
    # Existing app directory names are already normalized by the ApplicationSet.
    app_names = sorted([root_app, *(app.name for app in apps)])
    assert all(re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) for name in app_names)
    targets = sorted(scrape_targets(root, apps))
    assert len(set(targets)) == len(targets), "duplicate scrape identities"
    assert len(set(app_names)) == len(app_names), "duplicate Application names"

    def update(match):
        indent, kind = match.group("indent", "kind")
        if kind == "Applications":
            entries = [f"app_expected({json.dumps(name)})" for name in app_names]
        else:
            entries = [
                f"scrape_expected({', '.join(map(json.dumps, labels))})"
                for labels in targets
            ]
        return (
            f"{indent}# BEGIN GENERATED {kind}\n"
            f"{indent}expected = " + f"\n{indent}  or ".join(entries) + ",\n"
            f"{indent}# END GENERATED {kind}"
        )

    result, count = re.subn(
        r"^(?P<indent> *)# BEGIN GENERATED (?P<kind>Applications|scrapes)\n"
        r".*?^ *(?:# END GENERATED (?P=kind))$",
        update,
        original,
        flags=re.MULTILINE | re.DOTALL,
    )
    assert count == 2, "expected scrape and Application inventory markers"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    root = Path(__file__).resolve().parents[1]
    path = root / ALERTS
    if path.resolve() != path:
        raise SystemExit("Unexpected alert rules path")
    original = path.read_text()
    updated = generated_inventory(root, original)
    check = parser.parse_args().check
    if original != updated:
        if check:
            raise SystemExit("Stale Grafana inventory. Run task generate.")
        with NamedTemporaryFile(dir=path.parent, delete=False, mode="w") as f:
            f.write(updated)
        Path(f.name).replace(path)
