"""A failed read of shared state must not expose diagnostics or provider inputs."""

import runpy
import subprocess


def test_audit_does_not_log_credentials(repo_root, monkeypatch, capsys):
    main = runpy.run_path(
        str(repo_root / "apps/selfhosted/github-drift/scripts/audit.py")
    )["main"]
    for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "GITHUB_TOKEN", "TMPDIR"):
        monkeypatch.setenv(key, "private-fixture")
    calls = []

    def run(args, **options):
        calls.append(args[1])
        assert options["capture_output"]
        return subprocess.CompletedProcess(
            args, int(args[1] == "plan"), b"private-fixture", b"private-fixture"
        )

    def denied(*args):
        raise ConnectionError("private-fixture")

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setitem(main.__globals__, "github", denied)
    monkeypatch.setitem(main.__globals__, "renovate", lambda: [])
    assert main() == 1
    assert calls == ["init", "plan"]
    out, err = capsys.readouterr()
    assert "OpenTofu plan failed" in out and "FAIL home-ops" in out
    assert "private-fixture" not in out + err
