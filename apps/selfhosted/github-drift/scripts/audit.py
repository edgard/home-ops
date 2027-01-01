"""Read the deployed GitHub policy and report only safe, actionable differences."""

import json
import os
import re
import subprocess
from datetime import UTC, datetime, timedelta
from http.client import HTTPSConnection
from pathlib import Path

LANGUAGES = {
    "home-ops": {"actions", "javascript-typescript", "python"},
    "homepage": {"actions", "javascript-typescript", "python"},
    "dotfiles": {"actions", "javascript-typescript", "python"},
    "iperf3_exporter": {"actions", "go", "python"},
    "routesmith": {"actions", "python", "rust", "swift"},
}
WEEKLY = {"home-ops", "routesmith"}
PUBLISHERS = {"iperf3_exporter", "routesmith"}


class GitHubError(Exception):
    """Only expose the HTTP status, never the API response or request."""


def github(repo, endpoint):
    client = HTTPSConnection("api.github.com", timeout=30)
    try:
        client.request(
            "GET",
            f"/repos/edgard/{repo}/{endpoint}",
            headers={
                "User-Agent": "home-ops-drift",
                "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                "X-GitHub-Api-Version": "2026-03-10",
            },
        )
        result = client.getresponse()
        if result.status != 200:
            raise GitHubError(f"GitHub HTTP {result.status}")
        return json.load(result)
    finally:
        client.close()


def coverage(repo):
    problems = []
    if repo in PUBLISHERS and github(repo, "immutable-releases")["enabled"] is not True:
        problems.append("immutable releases disabled")
    if repo in WEEKLY:
        if github(repo, "actions/workflows/codeql.yml")["state"] != "active":
            problems.append("weekly CodeQL workflow disabled")
    else:
        setup = github(repo, "code-scanning/default-setup")
        if setup["state"] != "configured" or LANGUAGES[repo] - set(setup["languages"]):
            problems.append("incomplete CodeQL default setup")

    # Require the latest result for each language on master, never a PR scan.
    recent = github(
        repo,
        "code-scanning/analyses?ref=refs/heads/master&tool_name=CodeQL&per_page=100",
    )
    cutoff = datetime.now(UTC) - timedelta(days=14)
    for language in sorted(LANGUAGES[repo]):
        matches = [a for a in recent if a["category"] == f"/language:{language}"]
        latest = max(matches, key=lambda a: a["created_at"], default=None)
        if (
            not latest
            or latest["error"]
            or datetime.fromisoformat(latest["created_at"]) < cutoff
        ):
            problems.append(f"missing, failed or stale CodeQL scan for {language}")
    return problems


def report_plan(result):
    # Raw JSON, diagnostics and the shared state can contain credentials.
    if result.returncode not in (0, 2):
        return ["OpenTofu plan failed. Check access and run task tf:plan locally."]
    refreshed = set()
    changes = []
    for line in result.stdout.splitlines():
        event = json.loads(line)
        if event["type"] == "refresh_complete":
            resource = event["hook"]["resource"]
            if resource["resource_type"] == "github_repository":
                refreshed.add(resource["resource_key"])
        if event["type"] == "planned_change":
            change = event["change"]
            if change["action"] != "read":
                changes.append(f"{change['action']} {change['resource']['addr']}")
    if refreshed != LANGUAGES.keys():
        changes.append("OpenTofu did not refresh the expected five repositories")
    if result.returncode == 2 and not changes:
        changes.append("OpenTofu detected changes. Review task tf:plan locally.")
    return changes


def plan():
    project = "/work/home-ops/terraform"
    env = {
        key: os.environ[key]
        for key in (
            "HOME",
            "TMPDIR",
            "PATH",
            "AWS_ACCESS_KEY_ID",
            "AWS_SECRET_ACCESS_KEY",
        )
    }
    env["TF_WORKSPACE"] = "default"

    def run(*args):
        return subprocess.run(
            ["/work/tofu", *args],
            env=env,
            cwd=project,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            umask=0o077,
            timeout=900,
        )

    if run("init", "-input=false", "-lockfile=readonly").returncode:
        return ["OpenTofu init failed. Check B2 read access and the provider lock."]
    # Target only GitHub. Satisfy other required root inputs without granting access.
    for key in (
        "cloudflare_api_token",
        "cloudflare_zone_id",
        "tailscale_client_id",
        "tailscale_client_secret",
    ):
        env["TF_VAR_" + key] = "unused"
    env["GITHUB_TOKEN"] = env["TF_VAR_github_token"] = os.environ["GITHUB_TOKEN"]
    return report_plan(
        run(
            "plan",
            "-target=module.github",
            "-input=false",
            "-lock=false",
            "-detailed-exitcode",
            "-json",
        )
    )


def renovate():
    # Match the two top-level list entry forms in the mounted Renovate ConfigMap.
    config = Path("/renovate/renovate.yaml").read_text()
    repos = re.findall(
        r"^  - (?:repository: )?edgard/([\w.-]+) *$", config, re.MULTILINE
    )
    if sorted(repos) != sorted(LANGUAGES):
        return ["deployed Renovate repository list differs from the audit inventory"]
    return []


def main():
    failed = False
    checks = {"OpenTofu": plan, "Renovate": renovate}
    checks.update({repo: lambda name=repo: coverage(name) for repo in LANGUAGES})
    for name, check in checks.items():
        try:
            problems = check()
        except GitHubError as error:
            problems = [str(error)]
        except Exception as error:
            # No exception bodies, command output, response data or tracebacks in Pod logs.
            problems = [f"check unavailable ({type(error).__name__})"]
        for problem in problems:
            print(f"FAIL {name}: {problem}")
            failed = True
        if not problems:
            print(f"OK {name}")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
