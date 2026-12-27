"""Publish only the selected, credential-free subset of a private Hermes backup."""

import hashlib
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import tempfile
import time
import uuid
import zipfile
from contextlib import ExitStack, closing
from datetime import UTC, datetime
from pathlib import Path

import yaml
from hermes_capture import (
    DATABASES,
    MAX_BYTES,
    digest,
    inspect_export,
    recovery_settings,
    require,
    schedules,
    selected,
    unique_mapping,
)


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        return unique_mapping(self.construct_pairs(node, deep=deep))


def sanitize(name, data):
    if name != "config.yaml":
        return data
    return recovery_settings(yaml.load(data, Loader=UniqueLoader))


def raise_error(error):
    raise error


# The full Hermes backup skips dependency and runtime trees even inside skills.
SKIP_DIRS = {
    "__pycache__",
    "node_modules",
    "backups",
    "state-snapshots",
    "checkpoints",
    "browser-profiles",
    "browser-profile",
    "venv",
    "site-packages",
}


def files(root, documents=False):
    require(root.is_dir() and not root.is_symlink(), "Missing or redirected source")
    device = root.stat().st_dev
    for directory, dirs, names in root.walk(on_error=raise_error):
        if not documents:
            if directory == root:
                dirs[:] = [d for d in dirs if d in ("memories", "skills", "cron")]
            elif directory == root / "cron":
                dirs.clear()
            else:
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        dirs[:] = [
            d
            for d in dirs
            if not d.startswith(".") and (directory / d).lstat().st_dev == device
        ]
        for name in names:
            path = directory / name
            relative = path.relative_to(root.parent if documents else root)
            if not selected(relative):
                continue
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode):
                continue
            require(
                info.st_dev == device and (not documents or info.st_nlink == 1),
                "Unexpected source mount or hard link",
            )
            yield str(relative), path, info


def document(path):
    return os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb")


def fingerprint(name, data):
    if name == "cron/jobs.json":
        # The transfer rewrites pause metadata, clears pending slots and
        # timestamps the store. Every job and its payload must survive.
        transient = {
            "enabled",
            "state",
            "paused_at",
            "paused_reason",
            "skip_missed_on_resume",
            "pending_slot",
        }
        # schedules aligns legacy and plural skill fields as pause_job does.
        jobs = schedules(data)
        for job in jobs.values():
            for field in transient:
                job.pop(field, None)
        data = json.dumps(jobs, sort_keys=True).encode()
    return hashlib.sha256(data).hexdigest()


def inventory(home, docs):
    expected = {}
    for name, path, info in files(home):
        if name in DATABASES:
            # Hermes uses SQLite backup(), including committed WAL pages. A live
            # gateway can keep writing. Track replacement, not size or mtime.
            expected[name] = (info.st_dev, info.st_ino)
        elif name == "cron/jobs.json":
            require(info.st_size <= 2 * MAX_BYTES, "Oversized schedule store")
            expected[name] = fingerprint(name, path.read_bytes())
        else:
            expected[name] = digest(path)
            if name.startswith("skills/"):
                bundled = home / "hermes-agent" / name
                if bundled.is_file() and digest(bundled) == expected[name]:
                    del expected[name]
    for name, path, _ in files(docs, documents=True):
        with document(path) as stream:
            expected[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    require(
        {"state.db", "config.yaml"} <= expected.keys(), "Incomplete source inventory"
    )
    return expected


def snapshot_digest(stream):
    # The CLI and Debian may use different SQLite versions. backup() rewrites
    # the file change counter, schema cookie, version-valid-for and writer
    # version. Ignore only these header fields for the source comparison.
    header = stream.read(100)
    result = hashlib.sha256(header[:24] + header[28:40] + header[44:92])
    for block in iter(lambda: stream.read(1024**2), b""):
        result.update(block)
    return result.digest()


def snapshot(database, source, member, scratch):
    connection, version = database
    # Match the CLI's one-step WAL backup. sqlite3 retries BUSY indefinitely
    # without a progress callback, even with a connection timeout.
    deadline = time.monotonic() + 10

    def progress(status, remaining, total):
        if status & 255 in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            require(time.monotonic() < deadline, "SQLite snapshot busy")

    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        target = Path(tmp) / member.filename
        with closing(sqlite3.connect(target)) as copy:
            connection.backup(copy, progress=progress)
        require(target.stat().st_size <= 2 * MAX_BYTES, "Oversized SQLite snapshot")
        # Compare like-for-like snapshots when idle. Under concurrent commits
        # only our own point-in-time copy is authoritative.
        if connection.execute("PRAGMA data_version").fetchone() == version:
            with source.open(member) as stream, target.open("rb") as copy:
                require(
                    snapshot_digest(stream) == snapshot_digest(copy),
                    "SQLite source inventory mismatch",
                )
        return target.read_bytes()


def publish(raw, docs, destination, backup=None):
    home = docs.parent / ".hermes"
    before = inventory(home, docs)
    with ExitStack() as stack:
        databases = {}
        for name in DATABASES.keys() & before.keys():
            uri = (home / name).as_uri() + "?mode=ro"
            db = stack.enter_context(
                closing(sqlite3.connect(uri, uri=True, timeout=10))
            )
            databases[name] = db, db.execute("PRAGMA data_version").fetchone()
        if backup:
            backup(raw)
        package(raw, docs, destination, before, databases)


def package(raw, docs, destination, before, databases):
    home = docs.parent / ".hermes"
    generation = uuid.uuid4().hex
    directory = destination / ("generation-" + generation)
    directory.mkdir(mode=0o700)
    archive = directory / "export.zip"
    used = 0
    hashes = {}

    def add(name, data):
        nonlocal used
        used += len(data)
        require(used <= 2 * MAX_BYTES, "Uncompressed export exceeds budget")
        require(name in before and name not in hashes, "Source inventory mismatch")
        if name not in DATABASES:
            require(
                fingerprint(name, data) == before[name], "Source inventory mismatch"
            )
        data = sanitize(name, data)
        hashes[name] = hashlib.sha256(data).hexdigest()
        output.writestr(name, data)

    with (
        zipfile.ZipFile(raw) as source,
        zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as output,
    ):
        for member in source.infolist():
            name = member.filename
            path = Path(name)
            if path.parts and path.parts[0] != "Documents" and selected(path):
                require(
                    not path.is_absolute()
                    and ".." not in path.parts
                    and str(path) == name
                    and member.file_size + used <= 2 * MAX_BYTES
                    and not stat.S_ISLNK(member.external_attr >> 16),
                    "Unexpected backup entry",
                )
                if name in databases:
                    data = snapshot(databases[name], source, member, raw.parent)
                else:
                    data = source.read(member)
                if name.startswith("skills/") and name not in before:
                    bundled = home / "hermes-agent" / path
                    if bundled.is_file() and digest(bundled) == fingerprint(name, data):
                        continue
                add(name, data)
                del data
        for name, path, _ in files(docs, documents=True):
            with document(path) as stream:
                add(name, stream.read(2 * MAX_BYTES - used + 1))

    require(hashes.keys() == before.keys(), "Incomplete export inventory")
    manifest = directory / "manifest.json"
    manifest.write_text(
        json.dumps(
            dict(
                version=2,
                inventory=hashes,
                generation=generation,
                utc=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                bytes=archive.stat().st_size,
                sha256=digest(archive),
            )
        )
    )
    inspect_export(directory)
    require(inventory(home, docs) == before, "Source inventory changed")
    for path in (manifest, archive):
        path.chmod(0o640)
    directory.chmod(0o750)
    link = destination / (".ready-" + generation)
    link.symlink_to(directory.name)
    link.replace(destination / "current")


def backup(raw):
    subprocess.run(
        [
            "/home/hermes/.local/bin/hermes",
            "backup",
            "--routines-paused",
            "--output",
            str(raw),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def prune(destination):
    current = (destination / "current").resolve()
    for path in destination.glob("generation-*"):
        if path != current:
            shutil.rmtree(path)


if __name__ == "__main__":
    destination = Path("/run/hermes-transfer/data")
    prune(destination)
    try:
        with tempfile.TemporaryDirectory(dir="/var/tmp") as tmp:
            raw = Path(tmp) / "raw.zip"
            docs = Path("/home/hermes/Documents")
            publish(raw, docs, destination, backup)
    except Exception:
        raise SystemExit(
            "Failed to verify the private export. Check the source and capacity."
        ) from None
    finally:
        prune(destination)
