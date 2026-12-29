import configparser
import hashlib
import os
import subprocess
import sys

import pytest
import yaml


def test_secondary_ingress_cannot_reach_primary_http_or_credentials(repo_root):
    app = repo_root / "apps/selfhosted/forgejo"
    values = yaml.safe_load((app / "values.yaml").read_text())
    main = values["controllers"]["main"]
    init = main["initContainers"]
    assert init["database"].get("dependsOn") == "lan-guard"
    guard = init["lan-guard"]
    assert guard["enabled"] is main["enabled"]
    security = guard["securityContext"]
    assert security["capabilities"] == {"drop": ["ALL"], "add": ["NET_ADMIN"]}
    assert security["allowPrivilegeEscalation"] is False
    assert security["readOnlyRootFilesystem"] is True
    server = main["containers"]["app"]
    assert server["securityContext"]["capabilities"] == {"drop": ["ALL"]}
    for volume in values["persistence"].values():
        assert "globalMounts" not in volume
        assert "lan-guard" not in volume["advancedMounts"]["main"]

    # Pin the complete input allowlist: binding a socket does not constrain ingress.
    shell, flags, script = guard["command"]
    assert (shell, flags) == ("/bin/sh", "-ec")
    assert script.startswith("exec nft -f - <<'NFT'\n")
    assert "table inet forgejo_lan {" in script
    assert "type filter hook forward priority 0; policy drop;" in script
    assert "type filter hook input priority 0; policy drop;" in script
    lan = "ip saddr 192.168.1.0/24 ip daddr 192.168.1.242"
    assert [line.strip() for line in script.splitlines() if "accept" in line] == [
        'iifname { "eth0", "lo" } accept',
        f"{lan} ct direction reply ct state established,related accept",
        f"{lan} tcp dport 22 ct state new,established accept",
    ]


def test_mail_credentials_are_ephemeral_and_fail_closed(tmp_path, repo_root):
    app = repo_root / "apps/selfhosted/forgejo"
    script = (app / "scripts/start.sh").read_text()
    for path in ("/var/lib/gitea", "/run/forgejo", "/keys", "/mail", "/tmp/gitea"):
        (tmp_path / path[1:]).mkdir(parents=True)
        script = script.replace(path, f"{tmp_path}{path}")
    script = script.replace("/bootstrap", str(app / "config"))
    envsubst = tmp_path / "envsubst"
    envsubst.write_text(
        f"#!{sys.executable}\nimport os, string, sys\n"
        "sys.stdout.write(string.Template(sys.stdin.read()).substitute(os.environ))\n"
    )
    envsubst.chmod(0o700)
    for name, body in {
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

    def start(mode, switch="true", drill="false", pod_ip="10.244.0.17"):
        result = subprocess.run(
            ["sh", "-c", script, "start", "pod", mode],
            env={
                "PATH": f"{tmp_path}:{os.defpath}",
                "root": str(tmp_path / "var/lib/gitea"),
                "FORGEJO_MAIL_ENABLED": switch,
                "FORGEJO_DRILL": drill,
                **(
                    {"POD_IP": pod_ip} if mode == "serve" and pod_ip is not None else {}
                ),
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
        server = config["server"]
        http = pod_ip if mode == "serve" else "127.0.0.1"
        assert server["HTTP_ADDR"] == http
        assert server["LOCAL_ROOT_URL"] == f"http://{http}:3000/"
        assert (server["SSH_LISTEN_HOST"], server["SSH_LISTEN_PORT"]) == (
            ("0.0.0.0", "22") if mode == "serve" else ("127.0.0.1", "2222")
        )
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
    for invalid in (None, "", "0.0.0.0", "::1", "10.0.0.256", "10.0.0.1\n"):
        with pytest.raises(subprocess.CalledProcessError):
            start("serve", pod_ip=invalid)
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
