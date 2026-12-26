"""Publish only the selected, credential-free subset of a private Hermes backup."""

import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import tempfile
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import yaml
from hermes_capture import (
    DATABASES,
    MAX_BYTES,
    digest,
    inspect_export,
    require,
    selected,
)


def sanitize(name, data, scratch):
    if name == "config.yaml":
        settings = yaml.safe_load(data) or {}
        model = settings.get("model", {})
        default = model.get("default", "") if isinstance(model, dict) else model
        config = {"provider": "openai-codex"}
        if isinstance(default, str) and re.fullmatch("gpt-[a-z0-9.-]{1,60}", default):
            config["default"] = default
        return yaml.safe_dump(
            {"model": config, "auth": {"adopt_external_logins": False}}
        ).encode()
    if name == "cron/jobs.json":
        jobs = json.loads(data)["jobs"]
        require(
            isinstance(jobs, list) and all(job["enabled"] is False for job in jobs),
            "Unpaused schedule",
        )
    if name in DATABASES:
        require(data.startswith(b"SQLite format 3\0"), "Missing SQLite contents")
        database = scratch / name
        database.write_bytes(data)
        connection = sqlite3.connect(
            database.as_uri() + "?mode=ro&immutable=1", uri=True
        )
        try:
            require(
                connection.execute("PRAGMA quick_check").fetchall() == [("ok",)],
                "Broken SQLite snapshot",
            )
        finally:
            connection.close()
    return data


def documents(root):
    require(root.is_dir() and not root.is_symlink(), "Missing or redirected Documents")
    device = root.stat().st_dev
    for directory, dirs, files in root.walk(on_error=raise_error):
        dirs[:] = [
            d
            for d in dirs
            if not d.startswith(".") and (directory / d).stat().st_dev == device
        ]
        for name in files:
            path = directory / name
            relative = path.relative_to(root.parent)
            info = path.lstat()
            if not selected(relative) or not stat.S_ISREG(info.st_mode):
                continue
            require(
                info.st_dev == device and info.st_nlink == 1,
                "Unexpected document mount or hard link",
            )
            with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
                data = stream.read(2 * MAX_BYTES + 1)
            require(
                path.lstat().st_mtime_ns == info.st_mtime_ns
                and len(data) == info.st_size,
                "Document changed",
            )
            yield str(relative), data


def raise_error(error):
    raise error


def publish(raw, docs, destination, scratch):
    generation = uuid.uuid4().hex
    directory = destination / ("generation-" + generation)
    directory.mkdir(mode=0o700)
    archive = directory / "export.zip"
    used = 0

    def add(name, data):
        nonlocal used
        used += len(data)
        require(used <= 2 * MAX_BYTES, "Uncompressed export exceeds budget")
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
                data = source.read(member)
                # Reinstall unchanged shipped skills from the pinned guest checkout.
                if path.parts[0] == "skills":
                    bundled = Path("/home/hermes/.hermes/hermes-agent") / path
                    if bundled.is_file() and bundled.read_bytes() == data:
                        continue
                add(name, sanitize(name, data, scratch))
        for name, data in documents(docs):
            add(name, data)

    manifest = directory / "manifest.json"
    manifest.write_text(
        json.dumps(
            dict(
                generation=generation,
                utc=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                bytes=archive.stat().st_size,
                sha256=digest(archive),
            )
        )
    )
    inspect_export(directory)
    for path in (manifest, archive):
        path.chmod(0o640)
    directory.chmod(0o750)
    link = destination / (".ready-" + generation)
    link.symlink_to(directory.name)
    link.replace(destination / "current")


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
            publish(raw, Path("/home/hermes/Documents"), destination, Path(tmp))
    except Exception:
        raise SystemExit(
            "Failed to verify the private export. Check the source and capacity."
        ) from None
    finally:
        prune(destination)
