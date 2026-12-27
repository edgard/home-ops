"""Protect the private export boundary and prevent false recovery points."""

import ast
import hashlib
import json
import sqlite3
import zipfile
from datetime import UTC, datetime, timedelta

import pytest
import yaml


def test_publisher_imports_use_debian_python_syntax(repo_root):
    # The export service uses Debian's /usr/bin/python3, not the CI interpreter.
    for path in (
        "ansible/roles/hermes_backup/files/hermes_export.py",
        "apps/backup-system/backup-checks/scripts/hermes_capture.py",
    ):
        ast.parse(
            (repo_root / path).read_text(), filename=path, feature_version=(3, 13)
        )


@pytest.fixture
def export(repo_root, module_loader, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(
        str(repo_root / "apps/backup-system/backup-checks/scripts")
    )
    import hermes_capture

    publisher = module_loader("hermes_backup/files/hermes_export.py")
    home = tmp_path / ".hermes"
    home.mkdir()
    raw, docs = tmp_path / "private.zip", tmp_path / "Documents"
    docs.mkdir()
    (docs / "saved.txt").write_text("saved document")
    (docs / "browser-report.odt").write_bytes(b"saved report")
    project = tmp_path / "projects.txt"
    project.write_text("private worktree")
    (docs / "linked.txt").symlink_to(project)
    db = tmp_path / "source.db"
    with sqlite3.connect(db) as connection:
        connection.executescript("""
            CREATE TABLE schema_version(version INTEGER);
            INSERT INTO schema_version VALUES (35);
            CREATE TABLE sessions(id TEXT PRIMARY KEY, source TEXT, model TEXT,
                started_at REAL, ended_at REAL, message_count INTEGER, title TEXT);
            CREATE TABLE messages(id INTEGER PRIMARY KEY, session_id TEXT,
                role TEXT, content TEXT, timestamp REAL);
            INSERT INTO sessions(id,source,started_at) VALUES ('s','cli',1);
            INSERT INTO messages VALUES (1,'s','user','conversation',2);
        """)
    connection.close()
    job = {
        "id": "a",
        "schedule": {"kind": "interval", "minutes": 30},
        "skill": "browser-automation",
    }
    with zipfile.ZipFile(raw, "w") as archive:
        archive.write(db, "state.db")
        archive.writestr(".kube/config", "synthetic-cluster-secret")
        archive.writestr(
            "config.yaml",
            "model: {default: gpt-6.3-astra, provider: openai-codex, api_key: synthetic-secret}\n"
            "nous: {guest: true}\n"
            "approvals: {mode: manual, cron_mode: deny, single_query_mode: deny, unattended_mode: deny}\n"
            "plugins: {enabled: [untrusted], token: synthetic-secret}\n"
            "dashboard: {oauth: {client_id: 'agent:synthetic'}}",
        )
        paused = dict(job, enabled=False, state="paused", skills=[job["skill"]])
        archive.writestr("cron/jobs.json", json.dumps({"jobs": [paused]}))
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
    with zipfile.ZipFile(raw) as archive:
        archive.extractall(home)
    (home / "cron/jobs.json").write_text(json.dumps({"jobs": [job]}))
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
        seed = repo_root / "ansible/roles/hermes_guest/files/hermes.yml"
        defaults = yaml.safe_load(seed.read_text())
        assert (
            json.loads(config)
            == recovered
            == {
                "model": defaults["model"],
                "auth": {"adopt_external_logins": False},
            }
        )
        assert recovered["auth"]["adopt_external_logins"] is False
        restored = defaults | recovered
        assert restored["nous"]["guest"] is False
        assert restored["approvals"] == {
            "mode": "off",
            "cron_mode": "approve",
            "single_query_mode": "approve",
            "unattended_mode": "approve",
        }
        assert b"conversation" in archive.read("state.db")
        assert (
            json.loads(archive.read("cron/jobs.json"))["jobs"][0]["state"] == "paused"
        )
    before = current.resolve()
    (tmp_path / "Documents/saved.txt").write_text("access_token=synthetic-secret")
    with pytest.raises(ValueError, match="credential"):
        publisher.publish(tmp_path / "private.zip", tmp_path / "Documents", tmp_path)
    assert current.resolve() == before


@pytest.mark.parametrize("stale_db", [False, True])
def test_incomplete_backup_does_not_replace_ready_export(export, tmp_path, stale_db):
    publisher, _, current = export
    before = current.resolve()
    if stale_db:
        with sqlite3.connect(tmp_path / ".hermes/state.db") as db:
            db.execute("INSERT INTO messages VALUES (2,'s','user','new message',3)")
        db.close()
    else:
        (tmp_path / ".hermes/memories/another.md").write_text("missing from raw backup")
    with pytest.raises(ValueError, match="inventory"):
        publisher.publish(tmp_path / "private.zip", tmp_path / "Documents", tmp_path)
    assert current.resolve() == before


@pytest.mark.parametrize(
    "name,body,error",
    [
        (
            "cron/jobs.json",
            b'{"jobs":[{"id":"a","schedule":{"kind":"interval","minutes":30},"prompt":"run","enabled":true}]}',
            "Unpaused",
        ),
        (
            "cron/jobs.json",
            b'{"jobs":[{"id":"a","schedule":{"kind":"interval","minutes":30},"state":"paused"}]}',
            "payload",
        ),
        ("config.yaml", b'{"model":{"provider":"other"}}', "settings"),
        ("state.db", b"truncated", "SQLite"),
        ("state.db", "UPDATE schema_version SET version=999", "schema"),
        ("state.db", "ALTER TABLE messages DROP COLUMN content", "schema"),
        ("state.db", "DELETE FROM sessions", "relationship"),
        ("response_store.db", "CREATE TABLE unrelated(id)", "schema"),
        ("memory_store.db", "CREATE TABLE unrelated(id)", "schema"),
        ("memories/MEMORY.md", None, "inventory"),
        ("Documents/saved.txt", b"replacement", "inventory"),
    ],
)
def test_reject_invalid_state_even_with_matching_checksum(export, name, body, error):
    _, capture, current = export
    archive = current / "export.zip"
    manifest = current / "manifest.json"
    data = json.loads(manifest.read_bytes())
    with zipfile.ZipFile(archive) as source:
        contents = {key: source.read(key) for key in source.namelist()}
    if isinstance(body, str):
        db = sqlite3.connect(":memory:")
        if name in contents:
            db.deserialize(contents[name])
        db.execute(body)
        db.commit()
        body = db.serialize()
        db.close()
    if body is None:
        del contents[name]
    else:
        contents[name] = body
        if error != "inventory":
            data["inventory"][name] = hashlib.sha256(body).hexdigest()
    with zipfile.ZipFile(archive, "w") as target:
        for key, value in contents.items():
            target.writestr(key, value)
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
    receipt = (
        "verified-utc 2026-01-01T00:00:10Z\nsnapshot-guid 75\n"
        "snapshot-created-unix 122\nidentity-sha256 " + "a" * 64 + "\n"
    )
    with pytest.raises(ValueError, match="freeze"):
        capture.check_receipt(
            {"verified": 123, "utc": "1970-01-01T00:02:00Z"},
            receipt,
            "a" * 64,
            1767225610000,
        )
    (current / "export.zip").write_bytes(b"partial")
    with pytest.raises(ValueError, match="checksum"):
        capture.inspect_export(current)
