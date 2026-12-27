"""Protect the private export boundary and prevent false recovery points."""

import json
import sqlite3
import zipfile
from datetime import UTC, datetime, timedelta

import pytest
import yaml


@pytest.fixture
def export(repo_root, module_loader, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(
        str(repo_root / "apps/backup-system/backup-checks/scripts")
    )
    import hermes_capture

    publisher = module_loader("hermes_backup/files/hermes_export.py")
    raw, docs = tmp_path / "private.zip", tmp_path / "Documents"
    docs.mkdir()
    (docs / "saved.txt").write_text("saved document")
    (docs / "browser-report.odt").write_bytes(b"saved report")
    project = tmp_path / "projects.txt"
    project.write_text("private worktree")
    (docs / "linked.txt").symlink_to(project)
    db = tmp_path / "source.db"
    with sqlite3.connect(db) as connection:
        connection.execute("CREATE TABLE messages AS SELECT 'conversation' AS body")
    connection.close()
    with zipfile.ZipFile(raw, "w") as archive:
        archive.write(db, "state.db")
        archive.writestr(".kube/config", "synthetic-cluster-secret")
        archive.writestr(
            "config.yaml",
            "model: {default: gpt-test, provider: nous, api_key: synthetic-secret}\n"
            "nous: {guest: true}\n"
            "approvals: {mode: manual, cron_mode: deny, single_query_mode: deny, unattended_mode: deny}\n"
            "plugins: {enabled: [untrusted], token: synthetic-secret}\n"
            "dashboard: {oauth: {client_id: 'agent:synthetic'}}",
        )
        archive.writestr("cron/jobs.json", '{"jobs":[{"enabled":false}]}')
        archive.writestr("skills/browser-automation/SKILL.md", "restored skill")
        archive.writestr("skills/browser-profile/session.json", "synthetic-secret")
        archive.writestr("memories/MEMORY.md", "remember this")
        for path in (
            ".env",
            "auth.json",
            "shared/nous_auth.json",
            "webapp/sign-in-registration.json",
            "vault.key",
            "vault.json.enc",
            "browser-profile/Cookies",
        ):
            archive.writestr(path, "synthetic-secret")
    publisher.publish(raw, docs, tmp_path)
    return publisher, hermes_capture, tmp_path / "current"


def test_export_excludes_logins_projects_and_partial_replacements(
    export, tmp_path, repo_root
):
    publisher, _, current = export
    with zipfile.ZipFile(current / "export.zip") as archive:
        assert set(archive.namelist()) == {
            "Documents/saved.txt",
            "Documents/browser-report.odt",
            "state.db",
            "config.yaml",
            "cron/jobs.json",
            "skills/browser-automation/SKILL.md",
            "memories/MEMORY.md",
        }
        assert archive.read("Documents/saved.txt") == b"saved document"
        config = archive.read("config.yaml")
        assert b"synthetic-secret" not in config
        recovered = yaml.safe_load(config)
        assert recovered == {
            "model": {"provider": "openai-codex", "default": "gpt-test"},
            "auth": {"adopt_external_logins": False},
        }
        seed = repo_root / "ansible/roles/hermes_guest/files/hermes.yml"
        restored = yaml.safe_load(seed.read_text()) | recovered
        assert restored["nous"]["guest"] is False
        assert restored["approvals"] == {
            "mode": "off",
            "cron_mode": "approve",
            "single_query_mode": "approve",
            "unattended_mode": "approve",
        }
        assert b"conversation" in archive.read("state.db")
        assert not json.loads(archive.read("cron/jobs.json"))["jobs"][0]["enabled"]
    before = current.resolve()
    (tmp_path / "Documents/saved.txt").write_text("access_token=synthetic-secret")
    with pytest.raises(ValueError, match="credential"):
        publisher.publish(tmp_path / "private.zip", tmp_path / "Documents", tmp_path)
    assert current.resolve() == before


@pytest.mark.parametrize(
    "name,body,error",
    [
        ("cron/jobs.json", b'{"jobs":[{"enabled":true}]}', "Unpaused"),
        ("state.db", b"truncated", "SQLite"),
    ],
)
def test_reject_invalid_state_even_with_matching_checksum(export, name, body, error):
    _, capture, current = export
    archive = current / "export.zip"
    manifest = current / "manifest.json"
    with zipfile.ZipFile(archive) as source:
        contents = {key: source.read(key) for key in source.namelist()}
    contents[name] = body
    with zipfile.ZipFile(archive, "w") as target:
        for key, value in contents.items():
            target.writestr(key, value)
    data = json.loads(manifest.read_bytes())
    data.update(bytes=archive.stat().st_size, sha256=capture.digest(archive))
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match=error):
        capture.inspect_export(current)


def test_stale_interrupted_repeated_and_older_freeze(export, tmp_path, monkeypatch):
    _, capture, current = export
    now = datetime.now(UTC)
    with pytest.raises(ValueError, match="Stale"):
        capture.inspect_export(current, now + timedelta(hours=5))
    with pytest.raises(ValueError, match="changed"):
        capture.capture(current, tmp_path / "source.db", tmp_path / "restore")
    monkeypatch.setattr(capture, "matches", lambda generation: [{"id": "previous"}])
    with pytest.raises(ValueError, match="Already"):
        capture.capture(current, current / "manifest.json", tmp_path / "restore")
    with pytest.raises(ValueError, match="freeze"):
        capture.verify_mirror(
            {"verified": 123}, "snapshot-created-unix 122", tmp_path / "restore"
        )
    (current / "export.zip").write_bytes(b"partial")
    with pytest.raises(ValueError, match="checksum"):
        capture.inspect_export(current)
