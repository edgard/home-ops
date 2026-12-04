"""Check the ESO token's vault and fields. Return only the bootstrap Git identity."""

import json
import os
import subprocess
import sys


def read_application(vault, keys):
    token = os.environ.get("ESO_OP_SERVICE_ACCOUNT_TOKEN")
    if not token:
        raise ValueError("Missing ESO token")
    # The operator's signed-in account, Connect variables and other command
    # credentials must never authenticate this check on behalf of ESO.
    environment = {
        "HOME": os.environ["HOME"],
        "PATH": os.environ["PATH"],
        "OP_SERVICE_ACCOUNT_TOKEN": token,
        "OP_BIOMETRIC_UNLOCK_ENABLED": "false",
        "OP_CACHE": "false",
    }

    def run_op(*args):
        return subprocess.run(
            ["op", *args],
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=30,
        ).stdout

    vaults = json.loads(run_op("vault", "list", "--format=json"))
    if not isinstance(vaults, list) or [item["name"] for item in vaults] != [vault]:
        raise ValueError("Unexpected vault access")

    git_fields = {"argocd_repo_username/value", "argocd_repo_password/value"}
    if not git_fields.issubset(keys):
        raise ValueError("Missing Git references")
    git = {}
    for key in sorted(keys):
        value = run_op("read", "--no-newline", f"op://{vault}/{key}")
        if key in git_fields:
            if not value:
                raise ValueError("Empty repository credential")
            git[key.split("/")[0]] = value.decode("utf-8")
    return git


if __name__ == "__main__":
    try:
        credentials = read_application(sys.argv[1], set(sys.argv[2:]))
    except OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError:
        sys.exit("Application credential validation failed.")
    print(json.dumps(credentials))
