"""First registration only. Requires a reviewed empty runner inventory and a held poller."""

import argparse
import hashlib
import json
import os
import re
import secrets
from pathlib import Path

from enroll import create_password, get, kubectl, op, require

TITLES = {"uuid": "forgejo_runner_uuid", "token": "forgejo_runner_token"}


def require_hold():
    for kind in ("deployment", "externalsecret", "secret"):
        name = (
            "forgejo-runner" if kind == "deployment" else "forgejo-runner-credentials"
        )
        require(
            not kubectl("get", kind, name, "--ignore-not-found", "-o", "name"),
            "Expected a held, uncommissioned runner.",
        )
    pods = get("pods")["items"]
    require(
        not any(p["metadata"]["name"].startswith("forgejo-runner-") for p in pods),
        "Wait for all runner pods to stop.",
    )
    (pod,) = [
        p
        for p in pods
        if any(
            v.get("persistentVolumeClaim", {}).get("claimName") == "forgejo"
            for v in p["spec"].get("volumes", [])
        )
    ]
    require(
        pod["metadata"]["name"].startswith("forgejo-")
        and not pod["metadata"].get("deletionTimestamp")
        and pod["status"]["phase"] == "Running"
        and any(
            c["name"] == "app" and c["ready"]
            for c in pod["status"]["containerStatuses"]
        ),
        "Check the live server and claim consumers.",
    )
    return pod["metadata"]["name"]


def provision(owner, evidence):
    require(
        re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", owner), "Use one explicit owner."
    )
    require(
        evidence.is_absolute()
        and not any((p / ".git").exists() for p in evidence.resolve().parents),
        "Use an unused absolute evidence path outside Git.",
    )
    (vault,) = [v["id"] for v in op("vault", "list") if v["name"] == "Homelab"]
    scope = ("--vault", vault)
    inventory = op("item", "list", *scope, "--include-archive")
    require(
        not any(i["title"].casefold() in TITLES.values() for i in inventory),
        "Existing runner items found. Review the registration before continuing.",
    )
    pod = require_hold()
    identities = kubectl(
        "exec", pod, "-c", "app", "--", "cat", "/var/lib/gitea/.forgejo-identity"
    )
    require(
        (evidence.parent / "identity").read_bytes() == identities,
        "The active server does not match the enrollment record.",
    )
    with os.fdopen(
        os.open(evidence, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w"
    ) as out:
        token = secrets.token_hex(20)
        result = kubectl(
            "exec",
            "-i",
            pod,
            "-c",
            "app",
            "--",
            "forgejo",
            "-c",
            "/run/forgejo/app.ini",
            "forgejo-cli",
            "actions",
            "register",
            "--scope",
            owner,
            "--name",
            "homelab",
            "--secret-stdin",
            data=token.encode(),
        )
        uuid = result.decode().strip().splitlines()[-1]
        require(
            re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", uuid),
            "Check the resulting registration before continuing.",
        )
        record = {
            "owner": owner,
            "name": "homelab",
            "uuid": uuid,
            "status": "registered",
            "token_sha256": hashlib.sha256(token.encode()).hexdigest(),
        }
        json.dump(record, out, indent=2)
        out.flush()
        os.fsync(out.fileno())
        for field, value in (("uuid", uuid), ("token", token)):
            title = TITLES[field]
            create_password(scope, title, value.encode())
            (item,) = [
                i
                for i in op("item", "list", *scope, "--include-archive")
                if i["title"].casefold() == title
            ]
            saved = op("item", "get", item["id"], *scope, "--reveal")
            (actual,) = [f for f in saved["fields"] if f["label"] == "value"]
            require(
                saved["title"] == title
                and saved["category"] == "PASSWORD"
                and "workload" in saved["tags"]
                and actual["type"] == "CONCEALED"
                and not actual.get("section")
                and secrets.compare_digest(actual["value"], value),
                "Check the new registration and matching vault items. Keep polling held.",
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    try:
        provision(args.owner, args.evidence)
    except OSError, ValueError, KeyError, TypeError, IndexError, AttributeError:
        raise SystemExit(
            "Check registration, vault items and private evidence. Keep polling held."
        ) from None
    print(
        "Owner registration created and both vault items verified. Keep polling held for delivery checks."
    )
