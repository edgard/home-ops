import configparser
import hashlib
import os
import subprocess

import pytest
import yaml


def test_mail_credentials_are_ephemeral_and_fail_closed(tmp_path, repo_root):
    app = repo_root / "apps/selfhosted/forgejo"
    script = (app / "scripts/start.sh").read_text()
    for path in ("/var/lib/gitea", "/run/forgejo", "/keys", "/mail", "/tmp/gitea"):
        (tmp_path / path[1:]).mkdir(parents=True)
        script = script.replace(path, f"{tmp_path}{path}")
    script = script.replace("/bootstrap", str(app / "config"))
    for name, body in {
        "envsubst": 'sed "s/\\$MAIL_ENABLED/$MAIL_ENABLED/g"',
        "ssh-keygen": 'echo synthetic > "$root/ssh/ssh_host_ed25519_key"\necho "256 synthetic"',
        "forgejo": """case "$1" in
            migrate) echo "SQLite format 3" > "$root/data/forgejo.db" ;;
            --version) echo test ;;
        esac""",
    }.items():
        tool = tmp_path / name
        tool.write_text(f"#!/bin/sh\n{body}\n")
        tool.chmod(0o700)

    keys = tmp_path / "keys"
    metadata = "VERSION test\n"
    items = ""
    secret = yaml.safe_load(
        (app / "manifests/forgejo-credentials.externalsecret.yaml").read_text()
    )
    for field in secret["spec"]["data"]:
        key = field["secretKey"]
        (keys / key).write_text(key)
        metadata += f"{key} {hashlib.sha256(key.encode()).hexdigest()}\n"
        items += f"{key} item 1\n"
    mail = tmp_path / "mail/..data"
    mail.mkdir()
    (mail / "login").write_text("login@example.org")
    (mail / "from").write_text("sender@example.org")
    password = mail / "password"
    password.write_text("test-only")

    def start(mode, switch="true", drill="false"):
        result = subprocess.run(
            ["sh", "-c", script, "start", mode],
            env={
                "PATH": f"{tmp_path}:{os.defpath}",
                "root": str(tmp_path / "var/lib/gitea"),
                "FORGEJO_MAIL_ENABLED": switch,
                "FORGEJO_DRILL": drill,
            },
            input=metadata + items,
            text=True,
            capture_output=True,
            check=True,
        )
        for value in ("test-only", "@example.org"):
            assert value not in result.stdout + result.stderr
        config = configparser.ConfigParser(allow_unnamed_section=True)
        config.read(tmp_path / "run/forgejo/app.ini")
        mailer = config["mailer"]
        enabled = mailer.getboolean("ENABLED")
        assert enabled == config["service"].getboolean("ENABLE_NOTIFY_MAIL")
        if not enabled:
            assert not {"user", "from", "passwd"}.intersection(mailer)
            assert not (tmp_path / "run/forgejo/smtp.curl").exists()
        return mailer

    # A refresh after the operator's mounted-key check must leave the PVC empty.
    installation = keys / "INSTALLATION_ID"
    installation.write_text("substituted")
    with pytest.raises(subprocess.CalledProcessError) as failure:
        start("enroll")
    assert "substituted" not in failure.value.stderr + failure.value.stdout
    assert not list((tmp_path / "var/lib/gitea").iterdir())
    installation.write_text(installation.name)
    assert "PASSWD" not in start("enroll")
    config = start("serve")
    assert "USER" not in config and "PASSWD" not in config
    assert config["FROM"] == "sender@example.org"
    credentials = tmp_path / "run/forgejo/smtp.curl"
    assert credentials.read_text().strip() == 'user = "login@example.org:test-only"'
    assert credentials.stat().st_mode & 0o077 == 0
    assert config["PROTOCOL"] == "sendmail"
    password.unlink()
    assert "PASSWD" not in start("serve")
    password.write_text("test-only")
    for mode in ("private", "verify"):
        assert "PASSWD" not in start(mode)
        assert "PASSWD" not in start(mode, drill="true")
    assert "PASSWD" not in start("serve", "false")
    for unsafe in ("", "test-only\n", "test-only\x00", "test-only\n[server]"):
        password.write_text(unsafe)
        assert start("serve").getboolean("ENABLED") is False
