"""Run operator playbooks with their declared 1Password references."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

FILES = Path(__file__).resolve().parent
SCOPE_FILES = {
    "talos": [FILES / "talos.env"],
    "platform": [FILES / "platform.env"],
    "cluster": [FILES / "talos.env", FILES / "platform.env"],
    "terraform": [FILES / "terraform.env"],
}
PLAYBOOK_SCOPES = {
    "talos-generate.yml": "talos",
    "cluster-create.yml": "talos",
    "platform-bootstrap.yml": "platform",
    "platform-claims.yml": "platform",
    "platform-handoff.yml": "platform",
    "secrets-sync-cluster-token.yml": "platform",
    "terraform-plan.yml": "terraform",
    "terraform-apply.yml": "terraform",
    "secrets-refresh.yml": None,
}
# Local paths, cluster targets, and recovery confirmations accepted by the roles.
SETTINGS = set(
    """
    HOME USER LOGNAME PATH LANG TERM TMPDIR XDG_CONFIG_HOME XDG_CACHE_HOME
    XDG_RUNTIME_DIR KUBECONFIG KUBE_CONTEXT REPO_ROOT ANSIBLE_PYTHON_INTERPRETER
    TALOS_CLUSTER_NAME TALOS_INSTALL_DISK TALOS_NODE TALOSCONFIG TALOS_CONFIG_DIR
    TALOS_CONTROLPLANE_CONFIG_PATH TALOS_INSTALL_SERIAL TALOS_INSTALL_WWID
    TALOS_UPLINK_MAC TALOS_MAINTENANCE_NODE TALOS_MAINTENANCE_FINGERPRINT
    DEBUG_IMAGE ZFS_POOL_GUID ZFS_MEMBER_PARTUUIDS PLATFORM_NEW_APPDATA
    PLATFORM_RECOVERY_FILE PLATFORM_HANDOFF_CONFIRM TERRAFORM_DIR TOFU_BINARY_PATH
""".split()
)


def local_settings(host):
    return {k: v for k, v in host.items() if k in SETTINGS or k.startswith("LC_")}


def provider_environment(host):
    env = local_settings(host)
    env.update(
        {
            k: v
            for k, v in host.items()
            if k in {"OP_ACCOUNT", "OP_CONFIG_DIR", "OP_SESSION"}
            or k.startswith("OP_SESSION_")
        }
    )
    # op run scans its entire inherited environment in addition to --env-file.
    if any("op://" in value.lower() for value in env.values()):
        raise SystemExit("Unexpected secret reference in operator environment.")
    env["OP_BIOMETRIC_UNLOCK_ENABLED"] = "false"
    return env


def command_environment(host, scope):
    env = local_settings(host)
    for path in SCOPE_FILES.get(scope, []):
        for line in path.read_text().splitlines():
            name = line.split("=", 1)[0]
            if not host.get(name):
                raise SystemExit(f"Scoped credential is empty or missing: {name}")
            env[name] = host[name]
    return env


def verified_cluster_revision():
    """Check the workstation checkout against the canonical SSH remote before op run."""
    root = FILES.parents[3]
    env = {
        key: os.environ[key]
        for key in ("HOME", "PATH", "USER", "LOGNAME", "TMPDIR", "SSH_AUTH_SOCK")
        if key in os.environ
    }
    env.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_SSH_COMMAND="ssh -o BatchMode=yes -o StrictHostKeyChecking=yes",
    )

    def git(*args, cwd):
        return subprocess.run(
            ["git", *args],
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        ).stdout.strip()

    try:
        # Keep repository-local URL rewrites out of the canonical remote lookup.
        remote = git(
            "ls-remote",
            "--exit-code",
            "git@github.com:edgard/home-ops.git",
            "refs/heads/master",
            cwd="/",
        )
        revision, ref = remote.split()
        if ref != "refs/heads/master" or not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError
        git("diff", "--quiet", "HEAD", "--", cwd=root)
        if git("rev-parse", "HEAD", cwd=root) != revision:
            raise ValueError
    except OSError, subprocess.SubprocessError, ValueError:
        raise SystemExit(
            "Cluster creation needs a clean tracked checkout at canonical master "
            "and workstation SSH access to git@github.com:edgard/home-ops.git."
        ) from None
    return revision


def select_account(env):
    if env.get("OP_ACCOUNT"):
        return env["OP_ACCOUNT"]
    result = subprocess.run(
        ["op", "account", "list", "--format=json"],
        env=env,
        capture_output=True,
        check=True,
        timeout=30,
    )
    accounts = json.loads(result.stdout)
    if len(accounts) != 1:
        raise SystemExit(
            "Configure one local account with `op account add` or export OP_ACCOUNT to select one."
        )
    return accounts[0]["user_uuid"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("login", "check", "run"))
    parser.add_argument("target", nargs="?", default="cluster")
    parser.add_argument("--resolved", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--verified-revision", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.action == "run":
        if args.target not in PLAYBOOK_SCOPES:
            parser.error("unknown scoped playbook")
        scope = PLAYBOOK_SCOPES[args.target]
    else:
        if args.target not in SCOPE_FILES:
            parser.error("unknown credential scope")
        scope = args.target

    if args.resolved or scope is None:
        env = command_environment(os.environ, scope)
        if args.action == "check":
            print(f"Resolved {scope} credentials.")
            return
        playbook = FILES.parents[2] / "playbooks" / args.target
        ansible = str(Path(sys.executable).with_name("ansible-playbook"))
        command = [ansible, str(playbook)]
        if args.target == "cluster-create.yml":
            if not re.fullmatch(r"[0-9a-f]{40}", args.verified_revision or ""):
                raise SystemExit("Missing verified cluster bootstrap revision.")
            env["REPO_ROOT"] = str(FILES.parents[3])
            command.extend(["-e", f"talos_verified_revision={args.verified_revision}"])
        os.execve(ansible, command, env)

    revision = (
        verified_cluster_revision()
        if args.action == "run" and args.target == "cluster-create.yml"
        else None
    )
    env = provider_environment(os.environ)
    env["PATH"] = os.pathsep.join(
        [
            str(Path(sys.executable).parent),
            str(Path.home() / ".local/bin"),
            env.get("PATH", os.defpath),
        ]
    )
    try:
        account = select_account(env)
        op = ["op", f"--account={account}"]
        if args.action == "login":
            result = subprocess.run(
                [*op, "whoami"], env=env, capture_output=True, timeout=30
            )
            if result.returncode:
                raise SystemExit(
                    'Sign in in your current shell with `eval "$(op signin --account <account>)"`, then retry.'
                )
            print("1Password terminal session is authenticated.")
            return
        command = [*op, "run"]
        for path in SCOPE_FILES[scope]:
            command.extend(["--env-file", str(path)])
        command.extend(
            [
                "--",
                sys.executable,
                "-I",
                __file__,
                args.action,
                args.target,
                "--resolved",
            ]
        )
        if revision is not None:
            command.extend(["--verified-revision", revision])
        os.execvpe("op", command, env)
    except FileNotFoundError:
        raise SystemExit(
            "Install 1Password CLI v2 to use operator credentials."
        ) from None
    except subprocess.SubprocessError, KeyError, ValueError, TypeError:
        raise SystemExit(
            "Could not read the configured 1Password account. Check `op account list` and OP_ACCOUNT."
        ) from None


if __name__ == "__main__":
    main()
