"""A refused enrollment must not replace a kubeconfig or disclose its contents."""

import json
import os
import runpy
import subprocess
import sys


def test_refuse_unrelated_kubeconfig(repo_root, tmp_path):
    helper = runpy.run_path(
        str(repo_root / "apps/workstations/hermes/operator/enroll_cluster.py")
    )
    config = tmp_path / ".kube/config"
    config.parent.mkdir()
    original = b'{"current-context":"other","token":"private-fixture"}'
    config.write_bytes(original)
    for link in (False, True):
        if link:
            config.rename(tmp_path / "other")
            config.symlink_to(tmp_path / "other")
        result = subprocess.run(
            [sys.executable, "-I", "-c", helper["INSTALL"]],
            input=b"private-candidate",
            env={"HOME": str(tmp_path), "PATH": os.defpath},
            capture_output=True,
        )
        assert result.returncode and b"Refusing" in result.stderr
        assert b"private-" not in result.stdout + result.stderr
        assert config.read_bytes() == original and config.is_symlink() == link


def test_renewal_preserves_same_named_foreign_config(repo_root, tmp_path):
    install = runpy.run_path(
        str(repo_root / "apps/workstations/hermes/operator/enroll_cluster.py")
    )["INSTALL"]
    config = tmp_path / ".kube/config"
    config.parent.mkdir()
    # Fail the test if a foreign config ever reaches candidate verification.
    kubectl = tmp_path / "kubectl"
    kubectl.write_text(
        '#!/bin/sh\ntouch "$HOME/contacted"\nprintf hermes-workstation\n'
    )
    kubectl.chmod(0o700)
    # Exercise the destination guard with a working candidate. The temporary
    # certificates are stand-ins; the caller checks names before authentication.
    openssl = tmp_path / "openssl"
    openssl.write_text(
        '#!/bin/sh\ncase "$*" in *-subject*) printf "subject=CN=hermes-workstation";; '
        'verify*) test "$2" = -no_check_time;; *) printf fixture;; esac\n'
    )
    openssl.chmod(0o700)
    candidate = {
        "kind": "Config",
        "apiVersion": "v1",
        "current-context": "hermes@homelab",
        "contexts": [
            {
                "name": "hermes@homelab",
                "context": {"cluster": "homelab", "user": "hermes-workstation"},
            }
        ],
        "clusters": [
            {
                "name": "homelab",
                "cluster": {
                    "server": "https://kubernetes.default.svc.cluster.local:443",
                    "certificate-authority-data": "dGVzdC1jYQ==",
                },
            }
        ],
        "users": [
            {
                "name": "hermes-workstation",
                "user": {
                    "client-certificate-data": "bmV3LWNsaWVudA==",
                    "client-key-data": "dGVzdC1rZXk=",
                },
            }
        ],
    }
    payload = json.dumps(candidate).encode()

    def renew(original):
        config.write_bytes(original)
        config.chmod(0o600)
        return subprocess.run(
            [sys.executable, "-I", "-c", install],
            input=payload,
            env={"HOME": str(tmp_path), "PATH": f"{tmp_path}:{os.defpath}"},
            capture_output=True,
        )

    for original in (
        payload.replace(b"kubernetes.default.svc.cluster.local", b"other.invalid"),
        payload.replace(
            b'"cluster": "homelab"', b'"cluster": "homelab", "namespace": "other"'
        ),
    ):
        result = renew(original)
        assert result.returncode and b"Refusing" in result.stderr
        assert not (tmp_path / "contacted").exists()
        assert config.read_bytes() == original
    previous = payload.replace(b"bmV3LWNsaWVudA==", b"b2xkLWNsaWVudA==")
    assert renew(previous).returncode == 0 and config.read_bytes() == payload
    assert (tmp_path / "contacted").exists()
