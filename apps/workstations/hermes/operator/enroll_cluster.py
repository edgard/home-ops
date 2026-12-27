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
import base64, fcntl, json, os, stat, sys, tempfile, subprocess
from pathlib import Path

def refuse():
    sys.exit('Refusing to overwrite an unrelated or changed kubeconfig')

def snapshot(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or info.st_nlink != 1 or info.st_mode & 0o077 or info.st_size > 1024**2):
        refuse()
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            refuse()
        return info.st_ino, info.st_ctime_ns, stream.read()

def openssl(*args, data):
    return subprocess.check_output(['openssl', *args], input=data, stderr=subprocess.DEVNULL, timeout=10)

def managed(raw, ca):
    obj = json.loads(raw)
    user = obj['users'][0]['user']
    if set(user) != {'client-certificate-data', 'client-key-data'}:
        refuse()
    expected = {
        'kind': 'Config', 'apiVersion': 'v1', 'current-context': 'hermes@homelab',
        'contexts': [{'name': 'hermes@homelab', 'context': {'cluster': 'homelab', 'user': 'hermes-workstation'}}],
        'clusters': [{'name': 'homelab', 'cluster': {
            'server': 'https://kubernetes.default.svc.cluster.local:443',
            'certificate-authority-data': ca}}],
        'users': [{'name': 'hermes-workstation', 'user': user}],
    }
    # This helper writes canonical JSON. Reject duplicate keys and local edits.
    if raw != json.dumps(expected).encode():
        refuse()
    cert = base64.b64decode(user['client-certificate-data'], validate=True)
    key = base64.b64decode(user['client-key-data'], validate=True)
    subject = openssl('x509', '-noout', '-subject', '-nameopt', 'RFC2253', data=cert)
    if subject.partition(b'=')[2].strip() != b'CN=hermes-workstation':
        refuse()
    if openssl('x509', '-noout', '-pubkey', data=cert) != openssl('pkey', '-pubout', '-passin', 'pass:', data=key):
        refuse()
    return cert

os.umask(0o077)
d = Path.home() / '.kube'
d.mkdir(mode=0o700, exist_ok=True)
if d.is_symlink() or d.stat().st_uid != os.getuid():
    sys.exit('Unsafe kubeconfig directory')
lock = os.open(d, os.O_DIRECTORY | os.O_NOFOLLOW)
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
d.chmod(0o700)
p = d / 'config'
try:
    before = snapshot(p)
    candidate = sys.stdin.buffer.read()
    ca = json.loads(candidate)['clusters'][0]['cluster']['certificate-authority-data']
    managed(candidate, ca)
    with tempfile.TemporaryDirectory(dir=d) as scratch:
        if before is not None:
            old_cert = managed(before[2], ca)
            # An expired certificate is a legitimate reason to renew.
            trust = Path(scratch) / 'ca.crt'
            trust.write_bytes(base64.b64decode(ca, validate=True))
            openssl('verify', '-no_check_time', '-purpose', 'sslclient', '-trusted', str(trust), data=old_cert)
        tmp = Path(scratch) / 'candidate'
        tmp.write_bytes(candidate)
        staged = snapshot(tmp)
        k = ['kubectl', '--request-timeout=15s', '--kubeconfig', str(tmp)]
        if subprocess.check_output(k+['auth','whoami','-o','jsonpath={.status.userInfo.username}'], stderr=subprocess.DEVNULL) != b'hermes-workstation':
            sys.exit('Unexpected Kubernetes identity')
        subprocess.run(k+['auth','can-i','*','*','--all-namespaces','--quiet'], check=True, stderr=subprocess.DEVNULL)
        if (d.is_symlink() or not os.path.samestat(d.stat(), os.fstat(lock))
                or snapshot(tmp) != staged or snapshot(p) != before):
            refuse()
        if before is None:
            os.link(tmp, p)
        else:
            tmp.replace(p)
except (OSError, KeyError, TypeError, IndexError, ValueError, subprocess.SubprocessError):
    refuse()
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
    run(
        *SSH,
        'test "$(id -un)" = hermes && command -v kubectl && command -v python3 && command -v openssl',
    )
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
