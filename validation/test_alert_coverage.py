"""Check desired inventory and exercise Grafana's queries with synthetic samples."""

import os
import subprocess
import tempfile
from pathlib import Path

import pytest
import yaml

from validation.alert_inventory import ALERTS, generated_inventory
from validation.sources import read_yaml


@pytest.fixture
def alert_config(repo_root):
    config = read_yaml(repo_root / ALERTS)["data"]
    rules = {
        rule["uid"]: (rule, group["interval"])
        for group in yaml.safe_load(config["rules.yaml"])["groups"]
        for rule in group["rules"]
    }
    return rules, yaml.safe_load(config["notifications.yaml"])


def test_alert_inventory_matches_desired_configuration(repo_root):
    config = (repo_root / ALERTS).read_text()
    assert config == generated_inventory(repo_root, config), (
        "run python -m validation.alert_inventory"
    )


def test_grafana_linear_key_is_scoped_to_relay(repo_root, alert_config):
    _, notifications = alert_config
    (point,) = (p for p in notifications["contactPoints"] if p["name"] == "Telegram")
    (linear,) = (r for r in point["receivers"] if r["uid"] == "home-ops-linear")
    assert linear["settings"]["url"] == "http://127.0.0.1:8089/alerts"
    credentials = read_yaml(
        repo_root / ALERTS.with_name("grafana-linear.externalsecret.yaml")
    )["spec"]
    assert credentials["secretStoreRef"] == {
        "name": "onepassword-store",
        "kind": "ClusterSecretStore",
    }
    assert credentials["data"] == [
        {
            "secretKey": "LINEAR_API_KEY",
            "remoteRef": {"key": "grafana_linear_api_key/password"},
        }
    ]
    values = read_yaml((repo_root / ALERTS).parents[1] / "values.yaml")
    containers = values["controllers"]["main"]["containers"]
    ref = {"secretRef": {"name": credentials["target"]["name"]}}
    assert containers["linear"]["envFrom"] == [ref]
    assert ref not in containers["app"]["envFrom"]


def test_dependency_no_data_has_one_notification_owner(alert_config):
    rules, notifications = alert_config
    (route,) = notifications["policies"][0]["routes"]
    assert route["mute_time_intervals"] == [notifications["muteTimes"][0]["name"]]
    names = []
    for uid in ("backup-overdue", "argocd-application-state"):
        rule, _ = rules[uid]
        assert rule["noDataState"] == "NoData"
        assert rule["execErrState"] == "Error"
        names.append(rule["title"])
    # Grafana numbers Sunday first; a Monday-to-Sunday range wraps and
    # fails provisioning. List each day explicitly instead.
    (interval,) = notifications["muteTimes"][0]["time_intervals"]
    assert interval == {
        "weekdays": [
            "sunday",
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
        ]
    }
    assert ["alertname", "=", "DatasourceNoData"] in route["object_matchers"]
    assert ["rulename", "=~", "|".join(names)] in route["object_matchers"]


@pytest.mark.skipif(
    not os.environ.get("VMALERT_TOOL"), reason="set VMALERT_TOOL for MetricsQL tests"
)
@pytest.mark.parametrize(
    ("uid", "instance", "input_series", "checks", "alert_times"),
    [
        (
            "monitoring-scrape",
            "dns-google",
            [
                ('up{job="uptime",instance="dns-google",group="dns"}', "1x10"),
                (
                    'probe_success{job="uptime",instance="dns-google",group="dns"}',
                    "1x4",
                ),
                ('up{job="victoria-metrics",instance="localhost:8428"}', "1x100"),
            ],
            [("4m", 0), ("6m", 1), ("75m", 1)],
            [("7m", False), ("8m", True), ("75m", True)],
        ),
        (
            "monitoring-scrape",
            "homelab",
            [
                ('up{job="node-exporter",instance="homelab"}', "1x4"),
                ('up{job="kubelet",instance="homelab"}', "1x100"),
            ],
            [("4m", 0), ("6m", 1), ("75m", 1)],
            [("7m", False), ("8m", True), ("75m", True)],
        ),
        (
            "monitoring-scrape",
            "argocd-application-controller-metrics.argocd.svc:8082",
            [
                (
                    'up{job="argocd-controller",instance="argocd-application-controller-metrics.argocd.svc:8082"}',
                    "1x40",
                ),
                ('up{job="kube-state-metrics"}', "1x40"),
                (
                    'kube_statefulset_replicas{job="kube-state-metrics",namespace="argocd",statefulset="argocd-application-controller"}',
                    "1x18 0x21",
                ),
            ],
            [("5m", 0), ("14m", 1), ("20m", 0)],
            [("14m", True), ("20m", False)],
        ),
        (
            "argocd-application-state",
            "grafana",
            [
                ('up{job="argocd-controller"}', "1x40"),
                (
                    'argocd_app_info{job="argocd-controller",namespace="argocd",name="root",sync_status="Synced",health_status="Healthy"}',
                    "1x40",
                ),
                (
                    'argocd_app_info{job="argocd-controller",namespace="argocd",name="grafana",sync_status="Synced",health_status="Healthy"}',
                    "1x3",
                ),
            ],
            [("3m", 0), ("5m", 1)],
            [("19m", False), ("20m", True)],
        ),
        (
            "argocd-application-state",
            "grafana",
            [
                ('up{job="argocd-controller"}', "1x30"),
                ('up{job="kube-state-metrics"}', "1x30"),
                (
                    'kube_statefulset_replicas{job="kube-state-metrics",namespace="argocd",statefulset="argocd-application-controller"}',
                    "0x30",
                ),
            ],
            [("25m", 0)],
            [("25m", False)],
        ),
        (
            "backup-overdue",
            "backup-store-mirror",
            [
                ('up{job="kube-state-metrics"}', "1x35"),
                (
                    'kube_cronjob_spec_suspend{job="kube-state-metrics",namespace="backup-system",cronjob="backup-store-mirror"}',
                    "1x18 0x16",
                ),
                (
                    'kube_cronjob_status_last_successful_time{job="kube-state-metrics",namespace="backup-system",cronjob="backup-store-mirror"}',
                    "_x35 946686900",
                ),
            ],
            [("18m", 0), ("19m", 1), ("35m", 0), ("40m", None)],
            [("33m", False), ("34m", True), ("35m", False), ("40m", False)],
        ),
        (
            "monitoring-scrape",
            "argocd-application-controller-metrics.argocd.svc:8082",
            [
                (
                    'up{job="argocd-controller",instance="argocd-application-controller-metrics.argocd.svc:8082"}',
                    "0x30",
                ),
                ('up{job="kube-state-metrics"}', "1x30"),
                (
                    'kube_statefulset_replicas{job="kube-state-metrics",namespace="argocd",statefulset="argocd-application-controller"}',
                    "1x30",
                ),
            ],
            [("12m", 1)],
            [("15m", True)],
        ),
        (
            "argocd-application-state",
            "grafana",
            [
                ('up{job="argocd-controller"}', "1x30"),
                (
                    'argocd_app_info{job="argocd-controller",namespace="argocd",name="root",sync_status="Synced",health_status="Healthy"}',
                    "1x30",
                ),
                (
                    'argocd_app_info{job="argocd-controller",namespace="argocd",name="grafana",health_status="Suspended"}',
                    "1x30",
                ),
            ],
            [("20m", 0)],
            [("25m", False)],
        ),
        (
            "backup-overdue",
            "backup-store-mirror",
            [
                ('up{job="kube-state-metrics"}', "1x36"),
                (
                    'kube_cronjob_spec_suspend{job="kube-state-metrics",namespace="backup-system",cronjob="backup-store-mirror"}',
                    "0x36",
                ),
                (
                    'kube_cronjob_status_last_successful_time{job="kube-state-metrics",namespace="backup-system",cronjob="backup-store-mirror"}',
                    "946577100x34 946686900",
                ),
            ],
            [("5m", 0), ("6m", 1), ("35m", 0)],
            [("20m", False), ("21m", True), ("35m", False)],
        ),
    ],
    ids=[
        "dns",
        "node",
        "controller-pause",
        "missing-app",
        "paused-apps",
        "backup-resume",
        "controller-down",
        "suspended-app",
        "stale-backup",
    ],
)
def test_metricsql_and_pending_windows(
    alert_config, uid, instance, input_series, checks, alert_times
):
    rules, _ = alert_config
    rule, interval = rules[uid]
    query, threshold = (item["model"] for item in rule["data"])
    evaluator = threshold["conditions"][0]["evaluator"]
    assert (
        rule["condition"] == threshold["refId"]
        and threshold["expression"] == query["refId"]
    )
    assert evaluator["type"] == "gt"
    (cutoff,) = evaluator["params"]

    # Keep one identity from the real instant expression so failures elsewhere
    # in the synthetic cluster do not affect the assertions.
    scoped = f'max by(instance) (({query["expr"]}) and on(instance) label_set(vector(1), "instance", "{instance}"))'
    scenarios = {
        "input_series": [
            dict(series=series, values=values) for series, values in input_series
        ],
        "metricsql_expr_test": [
            dict(
                expr=query["expr"] if value is None else scoped,
                eval_time=when,
                exp_samples=[]
                if value is None
                else [dict(labels=f'{{instance="{instance}"}}', value=value)],
            )
            for when, value in checks
        ],
        "alert_rule_test": [
            dict(
                eval_time=when,
                groupname="coverage",
                alertname=uid,
                exp_alerts=[dict(exp_labels={"instance": instance})] if firing else [],
            )
            for when, firing in alert_times
        ],
    }
    with tempfile.TemporaryDirectory(prefix="home-ops-alert-") as directory:
        directory = Path(directory)
        (directory / "rules.yml").write_text(
            yaml.safe_dump(
                {
                    "groups": [
                        dict(
                            name="coverage",
                            interval=interval,
                            rules=[
                                {
                                    "alert": uid,
                                    "expr": f"({scoped}) > {cutoff}",
                                    "for": rule["for"],
                                }
                            ],
                        )
                    ]
                }
            )
        )
        (directory / "test.yml").write_text(
            yaml.safe_dump(
                dict(
                    rule_files=["rules.yml"],
                    evaluation_interval=interval,
                    tests=[dict(interval="1m", **scenarios)],
                )
            )
        )
        subprocess.run(
            [os.environ["VMALERT_TOOL"], "unittest", "--files=test.yml"],
            cwd=directory,
            check=True,
            timeout=60,
        )
