import hashlib
import json
import os
import re
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

RULES = {
    "uptime-probe": "Uptime probe failed",
    "monitoring-scrape": "Monitoring scrape missing",
    "backup-overdue": "Backup overdue",
    "argocd-application-state": "Argo CD application needs attention",
}
TEAM = "af465c62-720b-45c1-abf5-3e1912fb5b66"
PROJECT = "a487fcaf-a7de-4fc9-9e1d-7899ce1cdfc5"
DONE = "bc9672f3-6b51-4bc6-b459-ac12d699a33e"
ORIGIN = "https://grafana.edgard.org"


def linear(query, variables):
    request = Request(
        "https://api.linear.app/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={
            "Authorization": os.environ["LINEAR_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    with urlopen(request, timeout=12) as response:
        return json.load(response)


def timestamp(value):
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,9})?Z", value):
        raise ValueError("timestamp")
    return datetime.fromisoformat(value)


def issue_input(alert):
    fingerprint = alert["fingerprint"]
    start = alert["start"]
    status = alert["status"]
    rule = alert["rule"]
    if not re.fullmatch(r"[0-9a-f]{16}", fingerprint):
        raise ValueError("fingerprint")
    started = timestamp(start)
    if status == "resolved" and timestamp(alert["end"]) < started:
        raise ValueError("recovery precedes firing")
    if status not in ("firing", "resolved") or rule not in (*RULES, "test", "unknown"):
        raise ValueError("alert")
    name = RULES.get(rule, "TestAlert" if rule == "test" else "Monitoring alert")
    details = [
        "Source: Homelab Grafana",
        f"Rule UID: {rule}",
        f"Fingerprint: {fingerprint}",
        f"Episode start (UTC): {start}",
        "Initial state: firing",
    ]
    if rule == "test":
        details.append("Synthetic delivery test. No remediation.")
    elif rule in RULES:
        details.append(f"{ORIGIN}/alerting/grafana/{rule}/view")
    # Linear accepts client-supplied issue IDs only in UUIDv4 format.
    episode = f"{ORIGIN}/{rule}/{fingerprint}/{start}".encode()
    issue_id = uuid.UUID(bytes=hashlib.sha256(episode).digest()[:16], version=4)
    return {
        "id": str(issue_id),
        "teamId": TEAM,
        "projectId": PROJECT,
        "title": f"[Grafana] {name} · Firing",
        "description": "\n\n".join(details),
    }


def deliver(issue):
    # The client-selected ID stays stable across retries and partial group deliveries.
    mutation = "mutation($i: IssueCreateInput!) { issueCreate(input: $i) { success } }"
    try:
        result = linear(mutation, {"i": issue})
    except HTTPError as error:
        if error.code not in (400, 409, 422):
            raise
        result = json.load(error)
    if ((result.get("data") or {}).get("issueCreate") or {}).get("success"):
        return
    # A repeat insertion of our deterministic primary key is already delivered.
    errors = result.get("errors", [])
    if len(errors) == 1:
        error = errors[0]
        if (
            error.get("message") == "conflict on insert of Issue"
            and error.get("extensions", {}).get("code") == "INPUT_ERROR"
        ):
            return
    raise RuntimeError("Linear did not confirm issue creation")


def recover(issue, end):
    # Both fields are deterministic. Retrying preserves the episode and operator notes.
    title = issue["title"].removesuffix(" · Firing") + f" · Recovered {end}"
    mutation = "mutation($id: String!, $i: IssueUpdateInput!) { issueUpdate(id: $id, input: $i) { success } }"
    result = linear(
        mutation, {"id": issue["id"], "i": {"title": title, "stateId": DONE}}
    )
    if not ((result.get("data") or {}).get("issueUpdate") or {}).get("success"):
        raise RuntimeError("Linear did not confirm recovery")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/alerts":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1048576:
                return self.send_error(413)
            alerts = [
                json.loads(line)
                for line in self.rfile.read(size).splitlines()
                if line.strip()
            ]
            if not isinstance(alerts, list) or not alerts:
                raise ValueError("alerts")
            issues = [issue_input(alert) for alert in alerts]
        except (ValueError, KeyError, TypeError) as error:
            reason = str(error)
            safe_reasons = {
                "fingerprint",
                "timestamp",
                "alerts",
                "alert",
                "recovery precedes firing",
            }
            print(
                "Invalid notification:",
                reason if reason in safe_reasons else type(error).__name__,
                flush=True,
            )
            return self.send_error(400)
        try:
            for alert, issue in zip(alerts, issues):
                if alert["status"] == "firing":
                    deliver(issue)
                elif not alert["administrative"]:
                    recover(issue, alert["end"])
        except Exception as error:
            print(f"Linear delivery failed ({type(error).__name__})", flush=True)
            return self.send_error(502)
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8089), Handler).serve_forever()
