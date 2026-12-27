"""One-time Forgejo enrollment. Never rotate, adopt or repair existing storage."""

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import subprocess
import time
from pathlib import Path

import yaml

KEYS = (
    "SECRET_KEY",
    "INTERNAL_TOKEN",
    "JWT_SECRET",
    "LFS_JWT_SECRET",
    "ACTIONS_ID_TOKEN_KEY",
    "INSTALLATION_ID",
)
POD = "forgejo-enroll"
DATA = "/var/lib/gitea"


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def run(tool, *args, data=b""):
    allowed = {"HOME", "PATH", "USER", "LANG", "TMPDIR"}
    if tool == "op":
        allowed.update({"OP_ACCOUNT", "OP_CONFIG_DIR", "OP_SESSION"})
        allowed.update(k for k in os.environ if k.startswith("OP_SESSION_"))
    elif tool == "kubectl":
        allowed.add("KUBECONFIG")
    env = {k: v for k, v in os.environ.items() if k in allowed}
    if tool == "op":
        env.update(OP_BIOMETRIC_UNLOCK_ENABLED="false", OP_CACHE="false")
    try:
        return subprocess.run(
            [tool, *args],
            env=env,
            input=data,
            capture_output=True,
            check=True,
            timeout=180,
        ).stdout
    except OSError, subprocess.SubprocessError:
        raise SystemExit(
            f"{tool} failed. Check access and inspect any partial work before retrying."
        ) from None


def generate(key):
    if key == "ACTIONS_ID_TOKEN_KEY":
        return run(
            "openssl",
            "genpkey",
            "-algorithm",
            "RSA",
            "-pkeyopt",
            "rsa_keygen_bits:2048",
        )
    if key == "INSTALLATION_ID":
        return secrets.token_hex(32).encode()
    secret = secrets.token_urlsafe(32).encode()
    if key != "INTERNAL_TOKEN":
        return secret

    # Match Forgejo's modules/generate.NewInternalToken, including the ephemeral signing key.
    def encode(raw):
        return base64.urlsafe_b64encode(raw).rstrip(b"=")

    header = encode(b'{"alg":"HS256","typ":"JWT"}')
    claims = encode(b'{"nbf":%d}' % int(time.time()))
    message = header + b"." + claims
    return message + b"." + encode(hmac.digest(secret, message, "sha256"))


def validate(key, value):
    if key == "ACTIONS_ID_TOKEN_KEY":
        require(
            value.startswith(b"-----BEGIN PRIVATE KEY-----\n"),
            "Expected a PKCS#8 private key.",
        )
        info = run("openssl", "rsa", "-check", "-noout", "-modulus", data=value)
        require(
            re.search(rb"(?m)^Modulus=[89A-F][0-9A-F]{511}$", info),
            "Expected a 2048-bit RSA key.",
        )
        return
    pattern = {
        "INSTALLATION_ID": rb"[0-9a-f]{64}",
        "INTERNAL_TOKEN": rb"[A-Za-z0-9_-]{36}\.[A-Za-z0-9_-]{24}\.[A-Za-z0-9_-]{43}",
    }.get(key, rb"[A-Za-z0-9_-]{43}")
    require(re.fullmatch(pattern, value), f"Invalid {key} format.")


def op(*args, body=None):
    data = json.dumps(body).encode() if body else b""
    return json.loads(run("op", "--format=json", *args, data=data))


def create_password(scope, title, value):
    item = op("item", "template", "get", "Password")
    item.update(title=title, tags=["workload"])
    # The Password template requires a built-in password. ESO reads /value.
    (password,) = [
        f
        for f in item["fields"]
        if f.get("purpose") == "PASSWORD" or f.get("id") == "password"
    ]
    require(password["type"] == "CONCEALED", "Unexpected Password template.")
    password["value"] = value.decode()
    item["fields"].append(
        {"type": "CONCEALED", "label": "value", "value": value.decode()}
    )
    op("item", "create", *scope, "-", body=item)


def credentials(provision):
    (vault,) = [v["id"] for v in op("vault", "list") if v["name"] == "Homelab"]
    scope = ("--vault", vault)
    inventory = op("item", "list", *scope, "--include-archive")
    active = {i["id"] for i in op("item", "list", *scope)}
    values, references, missing = {}, [], {}
    for key in KEYS:
        title = "forgejo_" + key.lower()
        matches = [i for i in inventory if i["title"].casefold() == title]
        if not matches and provision:
            missing[key] = title
            continue
        require(len(matches) == 1, f"Missing or ambiguous Homelab item {title}.")
        item_id = matches[0]["id"]
        require(
            item_id in active and matches[0]["title"] == title,
            f"Archived or conflicting item {title}.",
        )
        item = op("item", "get", item_id, *scope, "--reveal")
        version = item["version"]
        (field,) = [f for f in item["fields"] if f["label"] == "value"]
        require(
            re.fullmatch(r"[a-z0-9]{26}", item_id)
            and item["id"] == item_id
            and item["vault"]["id"] == vault
            and item["title"] == title
            and item["category"] == "PASSWORD"
            and "workload" in item["tags"]
            and type(version) is int
            and version > 0
            and field["type"] == "CONCEALED"
            and not field.get("section")
            and field["value"].strip(),
            f"Unexpected Homelab item {title}.",
        )
        values[key] = field["value"].encode()
        validate(key, values[key])
        references.append(f"{key} {item_id} {version}\n")
    if missing:
        created = {}
        for key, title in missing.items():
            value = generate(key)
            validate(key, value)
            create_password(scope, title, value)
            created[key] = value
        # A concurrent duplicate or a transformed field must block enrollment.
        values, references = credentials(False)
        require(
            values.items() >= created.items(), "Created credentials did not round-trip."
        )
    return values, references


def kubectl(*args, data=b""):
    return run(
        "kubectl", "--context", "admin@homelab", "-n", "selfhosted", *args, data=data
    )


def get(*args):
    return json.loads(kubectl("get", *args, "-o", "json"))


def preflight(uid, values):
    claim = get("pvc", "forgejo")
    require(
        claim["metadata"]["uid"] == uid
        and not claim["metadata"].get("deletionTimestamp")
        and claim["status"]["phase"] == "Bound"
        and claim["spec"]["storageClassName"] == "zfs-appdata",
        "Check the fresh Forgejo claim and binding.",
    )
    resources = get(
        "pods,deployments,statefulsets,daemonsets,replicasets,replicationcontrollers,jobs,cronjobs,services,httproutes.gateway.networking.k8s.io,tcproutes.gateway.networking.k8s.io"
    )["items"]
    (pod,) = [
        r for r in resources if r["kind"] == "Pod" and r["metadata"]["name"] == POD
    ]
    for resource in resources:
        if resource is pod:
            continue
        spec = resource["spec"]
        if resource["kind"] == "CronJob":
            spec = spec["jobTemplate"]["spec"]
        volumes = spec.get("template", {}).get("spec", spec).get("volumes", [])
        require(
            not resource["metadata"]["name"].startswith("forgejo")
            and all(
                v.get("persistentVolumeClaim", {}).get("claimName") != "forgejo"
                for v in volumes
            ),
            "Withdraw all Forgejo controllers, routes, services and other claim users.",
        )
    (container,) = pod["spec"]["containers"]
    mounts = {m["mountPath"]: m["name"] for m in container["volumeMounts"]}
    volumes = {v["name"]: v for v in pod["spec"]["volumes"]}
    require(
        not pod["metadata"].get("deletionTimestamp")
        and not pod["metadata"].get("ownerReferences")
        and pod["status"]["phase"] == "Running"
        and container["name"] == "app"
        and container["command"] == ["/bin/sleep", "3600"]
        and pod["spec"]["automountServiceAccountToken"] is False
        and volumes[mounts[DATA]]["persistentVolumeClaim"]["claimName"] == "forgejo"
        and volumes[mounts["/keys"]]["secret"]["secretName"] == "forgejo-credentials"
        and volumes[mounts["/bootstrap"]]["configMap"]["name"] == "forgejo-bootstrap"
        and volumes[mounts["/run/forgejo"]]["emptyDir"]["medium"] == "Memory",
        "Check the isolated enrollment pod and mounts.",
    )
    version = re.fullmatch(
        r"codeberg\.org/forgejo/forgejo:(\d+\.\d+\.\d+)-rootless", container["image"]
    )
    require(version, "Unexpected Forgejo image.")
    delivered = get("secret", "forgejo-credentials")["data"]
    require(
        {k: base64.b64decode(v, validate=True) for k, v in delivered.items()} == values,
        "The delivered Secret differs from Homelab.",
    )
    hashes = {k: hashlib.sha256(values[k]).hexdigest() for k in KEYS}
    mounted = kubectl("exec", POD, "--", "sha256sum", *(f"/keys/{k}" for k in KEYS))
    require(
        mounted == "".join(f"{h}  /keys/{k}\n" for k, h in hashes.items()).encode(),
        "Mounted keys differ from Homelab.",
    )
    require(
        not kubectl("exec", POD, "--", "ls", "-A", DATA),
        "Enrollment requires an empty claim.",
    )
    return f"VERSION {version[1]}\n" + "".join(f"{k} {h}\n" for k, h in hashes.items())


def enroll(args, values, references):
    prefix = preflight(args.claim_uid, values)
    path = args.evidence
    require(
        path.is_absolute()
        and not any((p / ".git").exists() for p in path.resolve().parents),
        "Use an absolute evidence path outside Git.",
    )
    # Reserve the file before writing the claim. An interrupted attempt needs manual review.
    with os.fdopen(
        os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb"
    ) as file:
        kubectl(
            "exec",
            "-i",
            POD,
            "--",
            "/bin/sh",
            "/bootstrap/start.sh",
            "enroll",
            data="".join(references).encode(),
        )
        record = kubectl("exec", POD, "--", "cat", DATA + "/.forgejo-identity")
        suffix = "".join("ITEM " + line for line in references)
        public = kubectl("exec", POD, "--", "cat", "/run/forgejo/host.pub").split()
        require(
            len(public) >= 2 and public[0] == b"ssh-ed25519",
            "Missing SSH host identity.",
        )
        key = base64.b64decode(public[1], validate=True)
        fingerprint = (
            base64.b64encode(hashlib.sha256(key).digest()).rstrip(b"=").decode()
        )
        expected = f"{prefix}SSH SHA256:{fingerprint}\n{suffix}".encode()
        require(
            record == expected,
            "Identity mismatch. Keep Forgejo held and inspect privately.",
        )
        file.write(record)
        file.flush()
        os.fsync(file.fileno())


def enrollment_pod():
    """Render the regular mounts and image without starting Forgejo or a controller."""
    app = Path(__file__).resolve().parents[1]
    chart = yaml.safe_load((app / "app.yaml").read_text())["chart"]
    values = yaml.safe_load((app / "values.yaml").read_text())
    require(
        all(
            values[name]["main"]["enabled"] is False
            for name in ("controllers", "service", "route")
        )
        and values["configMaps"]["mode"]["data"]["mode"] == "private"
        and values["persistence"]["mail"]["enabled"] is False
        and not (app / "manifests/forgejo.tcproute.yaml").exists(),
        "Render only from a held server revision.",
    )
    rendered = run(
        "helm",
        "template",
        "forgejo",
        chart["repo"],
        "--version",
        chart["version"],
        "-n",
        "selfhosted",
        "-f",
        str(app / "values.yaml"),
        "--set",
        "controllers.main.enabled=true",
    )
    (pod,) = [
        r["spec"]["template"]["spec"]
        for r in yaml.safe_load_all(rendered)
        if r and r["kind"] == "Deployment"
    ]
    (container,) = pod["containers"]
    for field in (
        "startupProbe",
        "livenessProbe",
        "readinessProbe",
        "args",
        "ports",
        "env",
    ):
        container.pop(field, None)
    container["command"] = ["/bin/sleep", "3600"]
    pod.update(restartPolicy="Never", activeDeadlineSeconds=3600)
    print(
        json.dumps(
            {
                "apiVersion": "v1",
                "kind": "Pod",
                "metadata": {"name": POD, "namespace": "selfhosted"},
                "spec": pod,
            }
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    modes.add_parser("pod", help="Render the one-hour idle enrollment pod")
    modes.add_parser("provision", help="Create missing initial Homelab items only")
    initial = modes.add_parser(
        "enroll", help="Enroll a confirmed fresh, held Forgejo claim"
    )
    initial.add_argument("--claim-uid", required=True)
    initial.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    if args.action == "pod":
        enrollment_pod()
        return
    values, references = credentials(args.action == "provision")
    if args.action == "enroll":
        enroll(args, values, references)
        print("Enrollment verified. Preserve the private evidence file.")
    else:
        print("Verified the six Forgejo workload items.")


if __name__ == "__main__":
    try:
        main()
    except OSError, ValueError, KeyError, TypeError, AttributeError:
        raise SystemExit(
            "Check Homelab items, Kubernetes resources and the new evidence path. Keep Forgejo held."
        ) from None
