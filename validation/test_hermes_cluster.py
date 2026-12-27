"""A refused enrollment must not replace a kubeconfig or disclose its contents."""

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
