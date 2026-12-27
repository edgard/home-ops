"""Issue only a dedicated Hermes client certificate from the operator Mac."""

import base64
import json
import os
import shlex
import subprocess
import tempfile
from pathlib import Path

USER = "hermes-workstation"
CONTEXT = "hermes@homelab"
ADMIN = "admin@homelab"
SSH = [
    "ssh",
    "-T",
    "-o",
    "StrictHostKeyChecking=yes",
    "-o",
    "ForwardAgent=no",
    "hermes@hermes",
]
# Verify the candidate before atomically replacing our own single-context config.
INSTALL = r"""
import json, os, sys, tempfile, subprocess
from pathlib import Path
os.umask(0o077)
d = Path.home() / '.kube'
d.mkdir(mode=0o700, exist_ok=True)
if d.is_symlink() or d.stat().st_uid != os.getuid():
    sys.exit('Unsafe kubeconfig directory')
d.chmod(0o700)
p = d / 'config'
if p.is_symlink() or (p.exists() and (not p.is_file() or p.stat().st_uid != os.getuid())):
    sys.exit('Refusing kubeconfig symlink')
if p.exists():
    try:
        old = json.loads(p.read_bytes())
    except ValueError:
        sys.exit('Refusing to overwrite an unrelated kubeconfig')
    if old.get('current-context') != 'hermes@homelab' or any(
        [entry['name'] for entry in old.get(field, [])] != [name]
        for field, name in [('contexts','hermes@homelab'), ('clusters','homelab'), ('users','hermes-workstation')]
    ):
        sys.exit('Refusing to overwrite an unrelated kubeconfig')
with tempfile.NamedTemporaryFile(dir=d, delete=False) as f:
    tmp = Path(f.name)
try:
    tmp.write_bytes(sys.stdin.buffer.read())
    k = ['kubectl', '--request-timeout=15s', '--kubeconfig', str(tmp)]
    if subprocess.check_output(k+['auth','whoami','-o','jsonpath={.status.userInfo.username}']) != b'hermes-workstation':
        sys.exit('Unexpected Kubernetes identity')
    subprocess.run(k+['auth','can-i','*','*','--all-namespaces','--quiet'], check=True)
    tmp.replace(p)
finally:
    tmp.unlink(missing_ok=True)
"""


def run(*args, data=None):
    return subprocess.run(
        args, input=data, stdout=subprocess.PIPE, timeout=60, check=True
    ).stdout


def kube(*args, data=None):
    return run("kubectl", "--context", ADMIN, "--request-timeout=20s", *args, data=data)


def issue(key):
    request = run(
        "openssl",
        "req",
        "-new",
        "-newkey",
        "rsa:3072",
        "-nodes",
        "-subj",
        f"/CN={USER}",
        "-keyout",
        str(key),
    )
    spec = {
        "request": base64.b64encode(request).decode(),
        "signerName": "kubernetes.io/kube-apiserver-client",
        "expirationSeconds": 90 * 86400,
        "usages": ["client auth"],
    }
    obj = {
        "apiVersion": "certificates.k8s.io/v1",
        "kind": "CertificateSigningRequest",
        "metadata": {"generateName": "hermes-workstation-"},
        "spec": spec,
    }
    csr = json.loads(
        kube("create", "-f", "-", "-o", "json", data=json.dumps(obj).encode())
    )
    if any(csr["spec"].get(k) != v for k, v in spec.items()):
        raise SystemExit("Unexpected CSR; refusing approval")
    name = csr["metadata"]["name"]
    print("Approving dedicated client request:", name)
    # Preserve the returned UID and resourceVersion; never approve a replacement by name.
    csr["status"] = {
        "conditions": [
            {
                "type": "Approved",
                "status": "True",
                "reason": "HermesEnrollment",
                "message": "Operator requested workstation enrollment",
            }
        ]
    }
    kube(
        "replace",
        "--raw",
        f"/apis/certificates.k8s.io/v1/certificatesigningrequests/{name}/approval",
        "-f",
        "-",
        data=json.dumps(csr).encode(),
    )
    kube("wait", f"csr/{name}", "--for=jsonpath={.status.certificate}", "--timeout=40s")
    signed = json.loads(kube("get", "csr", name, "-o", "json"))
    if signed["metadata"]["uid"] != csr["metadata"]["uid"]:
        raise SystemExit("Request changed during issuance")
    cert = signed["status"]["certificate"]
    pem = base64.b64decode(cert, validate=True)
    subject = run(
        "openssl", "x509", "-noout", "-subject", "-nameopt", "RFC2253", data=pem
    )
    if subject.partition(b"=")[2].strip() != f"CN={USER}".encode():
        raise SystemExit("Unexpected certificate subject")
    if run("openssl", "x509", "-noout", "-pubkey", data=pem) != run(
        "openssl", "pkey", "-in", str(key), "-pubout"
    ):
        raise SystemExit("Certificate key mismatch")
    print(
        run("openssl", "x509", "-noout", "-enddate", "-checkend", "0", data=pem)
        .decode()
        .strip()
    )
    return cert


def main():
    os.umask(0o077)
    if (
        run("kubectl", "config", "current-context").strip() != ADMIN.encode()
        or kube(
            "config",
            "view",
            "--minify",
            "-o",
            "jsonpath={.contexts[0].context.cluster}",
        )
        != b"homelab"
    ):
        raise SystemExit("Select admin@homelab on the operator Mac")
    binding = json.loads(
        kube("get", "clusterrolebinding", "hermes-workstation-admin", "-o", "json")
    )
    if binding["roleRef"]["name"] != "cluster-admin" or [
        (s["kind"], s["name"]) for s in binding["subjects"]
    ] != [("User", USER)]:
        raise SystemExit("Check the synced Hermes binding")
    run(*SSH, 'test "$(id -un)" = hermes && command -v kubectl && command -v python3')
    ca = kube(
        "config",
        "view",
        "--minify",
        "--flatten",
        "--raw",
        "-o",
        "jsonpath={.clusters[0].cluster.certificate-authority-data}",
    )
    if not base64.b64decode(ca, validate=True).startswith(
        b"-----BEGIN CERTIFICATE-----"
    ):
        raise SystemExit("No Kubernetes API CA")
    with tempfile.TemporaryDirectory() as work:
        key = Path(work) / "client.key"
        cert = issue(key)
        config = {
            "kind": "Config",
            "apiVersion": "v1",
            "current-context": CONTEXT,
            "contexts": [
                {"name": CONTEXT, "context": {"cluster": "homelab", "user": USER}}
            ],
            "clusters": [
                {
                    "name": "homelab",
                    "cluster": {
                        "server": "https://kubernetes.default.svc.cluster.local:443",
                        "certificate-authority-data": ca.decode(),
                    },
                }
            ],
            "users": [
                {
                    "name": USER,
                    "user": {
                        "client-certificate-data": cert,
                        "client-key-data": base64.b64encode(key.read_bytes()).decode(),
                    },
                }
            ],
        }
        run(
            *SSH, "python3 -c " + shlex.quote(INSTALL), data=json.dumps(config).encode()
        )
    print("Installed and verified hermes@homelab on the guest")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError) as error:
        raise SystemExit(
            f"Enrollment failed ({type(error).__name__}). Check the operator context, signer and SSH access."
        ) from None
