"""Verify the Linear boundary using the same relay source Grafana deploys."""

from pathlib import Path
from uuid import UUID

import yaml


def test_public_fields_and_episode_identity():
    manifest = Path(
        "apps/platform-system/grafana/manifests/grafana-linear.configmap.yaml"
    )
    relay = {}
    exec(yaml.safe_load(manifest.read_text())["data"]["relay.py"], relay)
    issue_input = relay["issue_input"]
    alert = {
        "fingerprint": "0123456789abcdef",
        "start": "2026-12-10T21:00:00Z",
        "status": "firing",
        "rule": "uptime-probe",
        "annotations": {"summary": "credential-canary"},
    }
    issue = issue_input(alert)
    assert UUID(issue["id"]).version == 4
    assert "credential-canary" not in str(issue)
    assert issue_input(dict(alert))["id"] == issue["id"]
    assert (
        issue_input(dict(alert, status="resolved", end="2026-12-10T21:30:00Z"))["id"]
        == issue["id"]
    )
    assert issue_input(dict(alert, start="2026-12-10T22:00:00Z"))["id"] != issue["id"]
    assert "No remediation" in issue_input(dict(alert, rule="test"))["description"]

    current = {"description": "Operator notes", "state": {"id": "active"}}
    writes = []

    def linear(query, variables):
        if query.startswith("query"):
            return {"data": {"issue": current}}
        writes.append(variables)
        current.update(
            description=variables["i"]["description"],
            state={"id": variables["i"]["stateId"]},
        )
        return {"data": {"issueUpdate": {"success": True}}}

    relay["linear"] = linear
    for _ in range(2):
        relay["recover"](issue, "2026-12-10T21:30:00Z")
    assert len(writes) == 1 and writes[0]["id"] == issue["id"]
    assert "Operator notes" in current["description"]
    assert "2026-12-10T21:30:00Z" in current["description"]
    assert current["state"]["id"] == relay["DONE"]
