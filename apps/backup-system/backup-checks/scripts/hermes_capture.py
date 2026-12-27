"""Verify one guest export against the local or receipt-pinned Kopia repository."""

import hashlib
import http.client
import json
import os
import re
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

SOURCE = {"host": "hermes", "userName": "documents", "path": "/work/export"}
MAX_BYTES = 256 * 1024**2
MAX_MANIFEST = 1024**2
# Hermes v1.1.1 conversation and optional store recovery columns.
DATABASES = {
    "state.db": {
        "schema_version": "version",
        "sessions": "id source model started_at ended_at message_count title",
        "messages": "id session_id role content timestamp",
    },
    # The optional Holographic plugin owns the remaining payload columns.
    "memory_store.db": {"facts": "id", "entities": "id"},
    "response_store.db": {
        "responses": "response_id data accessed_at",
        "conversations": "name response_id",
    },
}
DOCUMENTS = {
    ".md",
    ".txt",
    ".pdf",
    ".odt",
    ".ods",
    ".odp",
    ".docx",
    ".xlsx",
    ".pptx",
    ".csv",
    ".rtf",
}
SENSITIVE = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:sk-|gh[pousr]_|github_pat_)[a-zA-Z0-9_-]{16,}"
    rb"|\bBearer\s+[a-zA-Z0-9._/+~-]{16,}|\b(?:access_token|refresh_token|api[_-]?key|password)\b[\"']?\s*[:=]\s*[\"']?[a-zA-Z0-9._/+~-]{8,}",
    re.I,
)


def selected(path):
    if any(
        p.startswith(".")
        or re.search(
            r"auth[.]json|password|credential|cookie|vault|cache|private[._-]?key",
            p,
            re.I,
        )
        or re.search(
            r"(?:browser|chromium)(?:$|[.]|[-_ ]?(?:profile|data|state|session))",
            p,
            re.I,
        )
        for p in path.parts
    ):
        return False
    if path.parts[0] == "Documents":
        return path.suffix.lower() in DOCUMENTS
    if path.parts[0] in ("skills", "memories"):
        return path.suffix.lower() in {
            ".md",
            ".txt",
            ".py",
            ".sh",
            ".json",
            ".yaml",
            ".yml",
        }
    return str(path) in DATABASES.keys() | {
        "config.yaml",
        "cron/jobs.json",
        "SOUL.md",
        "USER.md",
    }


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def unique_mapping(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate mapping key")
        result[key] = value
    return result


def schedules(data):
    store = json.loads(data, object_pairs_hook=unique_mapping)
    require(
        isinstance(store, dict) and isinstance(store.get("jobs"), list),
        "Invalid schedule store",
    )
    jobs = {}
    for job in store["jobs"]:
        require(isinstance(job, dict), "Invalid schedule")
        key = job.get("id")
        schedule = job.get("schedule")
        require(
            isinstance(key, str)
            and key.strip()
            and key not in jobs
            and isinstance(schedule, dict)
            and type(job.get("enabled", True)) is bool,
            "Invalid schedule",
        )
        kind = schedule.get("kind")
        if kind == "interval":
            minutes = schedule.get("minutes")
            require(type(minutes) is int and minutes > 0, "Invalid interval")
        else:
            field = {"once": "run_at", "cron": "expr"}.get(kind)
            require(
                field
                and isinstance(schedule.get(field), str)
                and schedule[field].strip(),
                "Invalid schedule",
            )
        for field in ("prompt", "script", "skill"):
            require(
                job.get(field) is None or isinstance(job[field], str),
                "Invalid schedule payload",
            )
        # Match pause_job's ordered skill list, including explicit empty lists.
        skills = job.get("skills")
        if skills is None:
            skills = [job.get("skill") or ""]
        elif isinstance(skills, str):
            skills = [skills]
        require(
            isinstance(skills, list) and all(isinstance(s, str) for s in skills),
            "Invalid schedule payload",
        )
        names = (s.strip() for s in skills)
        skills = list(dict.fromkeys(name for name in names if name))
        require(
            skills
            or (job.get("prompt") or "").strip()
            or (job.get("script") or "").strip(),
            "Missing schedule payload",
        )
        job["skills"] = skills
        job["skill"] = skills[0] if skills else None
        jobs[key] = job
    return jobs


def check_database(name, connection):
    require(
        connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)],
        "Broken SQLite snapshot",
    )
    for table, columns in DATABASES[name].items():
        actual = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
        require(
            connection.execute(
                "SELECT type FROM sqlite_schema WHERE name=?", (table,)
            ).fetchone()
            == ("table",)
            and set(columns.split()) <= actual
            and (name != "memory_store.db" or len(actual) > 1),
            "Unsupported SQLite schema",
        )
    if name == "state.db":
        require(
            connection.execute("SELECT version FROM schema_version LIMIT 2").fetchall()
            == [(35,)],
            "Unsupported Hermes schema version",
        )
        orphan = """SELECT 1 FROM messages m LEFT JOIN sessions s ON s.id=m.session_id
                    WHERE s.id IS NULL LIMIT 1"""
    elif name == "response_store.db":
        orphan = """SELECT 1 FROM conversations c LEFT JOIN responses r ON r.response_id=c.response_id
                    WHERE r.response_id IS NULL LIMIT 1"""
    else:
        orphan = "PRAGMA foreign_key_check"
    require(connection.execute(orphan).fetchone() is None, "Broken SQLite relationship")


def recovery_settings(config):
    model = config.get("model") if isinstance(config, dict) else None
    default = model.get("default") if isinstance(model, dict) else None
    require(
        isinstance(default, str)
        and re.fullmatch("gpt-[a-z0-9.-]{1,60}", default)
        and model.get("provider") == "openai-codex",
        "Invalid recovery model settings",
    )
    # JSON is valid YAML. The slim capture image needs only the standard library.
    return json.dumps(
        {
            "model": {"provider": "openai-codex", "default": default},
            "auth": {"adopt_external_logins": False},
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()


def check_contents(name, data, *, legacy=False):
    require(not SENSITIVE.search(data), "Possible credential in export")
    if name == "config.yaml" and legacy:
        # Only the exact safe_dump output of the original guest publisher.
        require(
            re.fullmatch(
                rb"auth:\n  adopt_external_logins: false\nmodel:\n"
                rb"  default: gpt-[a-z0-9.-]{1,60}\n  provider: openai-codex\n",
                data,
            ),
            "Invalid legacy settings",
        )
    elif name == "config.yaml":
        # Comparing the canonical JSON bytes also rejects duplicate keys,
        # additional settings and false lookalikes such as 0.
        require(
            data == recovery_settings(json.loads(data)), "Invalid sanitized settings"
        )
    if name == "cron/jobs.json":
        require(
            all(job.get("enabled") is False for job in schedules(data).values()),
            "Unpaused schedule",
        )
    if name in DATABASES:
        require(data.startswith(b"SQLite format 3\0"), "Missing SQLite contents")
        with tempfile.TemporaryDirectory() as scratch:
            database = Path(scratch) / name
            database.write_bytes(data)
            uri = database.as_uri() + "?mode=ro&immutable=1"
            with closing(sqlite3.connect(uri, uri=True)) as connection:
                check_database(name, connection)


def inspect_export(directory, now=None, *, legacy=False):
    archive = directory / "export.zip"
    manifest = directory / "manifest.json"
    require(
        set(directory.iterdir()) == {archive, manifest}
        and all(p.is_file() and not p.is_symlink() for p in (archive, manifest))
        and manifest.stat().st_size <= (1024 if legacy else MAX_MANIFEST),
        "Expected an export and its manifest",
    )
    data = json.loads(manifest.read_bytes(), object_pairs_hook=unique_mapping)
    fields = {"generation", "utc", "bytes", "sha256"}
    # Pin the expected format out of band. Never select V1 on a V2 failure.
    if not legacy:
        fields.update(("version", "inventory"))
        require(
            isinstance(data, dict)
            and type(data.get("version")) is int
            and data["version"] == 2
            and isinstance(data.get("inventory"), dict),
            "Missing V2 inventory",
        )
    require(
        isinstance(data, dict)
        and set(data) == fields
        and type(data["bytes"]) is int
        and isinstance(data["generation"], str)
        and isinstance(data["utc"], str)
        and re.fullmatch("[a-f0-9]{32}", data["generation"])
        and 0 < archive.stat().st_size == data["bytes"] <= MAX_BYTES
        and digest(archive) == data["sha256"],
        "Invalid export or checksum",
    )
    captured = datetime.fromtimestamp(epoch(data["utc"]), UTC)
    if now is not None:
        require(
            timedelta() <= now - captured <= timedelta(hours=4),
            "Stale or future export",
        )
    with zipfile.ZipFile(archive) as z:
        require(
            {"state.db", "config.yaml"} <= set(z.namelist())
            and len(z.namelist()) == len(set(z.namelist()))
            and sum(i.file_size for i in z.infolist()) <= 2 * MAX_BYTES,
            "Incomplete or corrupt export",
        )
        if not legacy:
            require(
                set(z.namelist()) == data["inventory"].keys(),
                "Incomplete export inventory",
            )
        for entry in z.infolist():
            path = Path(entry.filename)
            require(
                path.parts
                and not path.is_absolute()
                and ".." not in path.parts
                and str(path) == entry.filename
                and selected(path)
                and not stat.S_ISLNK(entry.external_attr >> 16),
                "Unexpected file in export",
            )
            # Reading through EOF also checks the ZIP member's CRC.
            contents = z.read(entry)
            if not legacy:
                require(
                    hashlib.sha256(contents).hexdigest()
                    == data["inventory"][entry.filename],
                    "Export inventory hash mismatch",
                )
            check_contents(entry.filename, contents, legacy=legacy)
            del contents
    return {
        "generation": data["generation"],
        "utc": data["utc"],
        "manifest": digest(manifest),
    }


def kopia(*args, env=None):
    return json.loads(
        subprocess.check_output(["kopia", *args, "--json"], env=env),
        object_pairs_hook=unique_mapping,
    )


def matches(generation, tag="generation", env=None):
    require(re.fullmatch("[a-f0-9]{32}", generation), "Invalid generation")
    return kopia(
        "snapshot",
        "list",
        "--all",
        "--show-identical",
        "--incomplete",
        f"--tags={tag}:{generation}",
        env=env,
    )


def read_proof(generation, env=None):
    snapshots = matches(generation, "hermes-proof", env=env)
    require(len(snapshots) == 1, "Missing or duplicate capture proof")
    snapshot = snapshots[0]
    root = snapshot["rootEntry"]
    require(
        snapshot["source"] == dict(SOURCE, path="/work/proof.json")
        and snapshot["tags"]["tag:hermes-proof"] == generation
        and root["summ"]["numFailed"] == 0
        and not snapshot.get("incomplete")
        and root["type"] == "f"
        and 0 < root["size"] <= 1024
        and re.fullmatch("[a-z0-9]+", root["obj"]),
        "Invalid capture proof snapshot",
    )
    proof = json.loads(
        subprocess.check_output(["kopia", "show", root["obj"]], env=env),
        object_pairs_hook=unique_mapping,
    )
    require(proof["generation"] == generation, "Wrong proof generation")
    return proof


def verify(proof, output, env=None, *, legacy=False):
    snapshots = matches(proof["generation"], env=env)
    require(len(snapshots) == 1, "Missing or duplicate generation")
    snapshot = snapshots[0]
    root = snapshot["rootEntry"]
    require(
        snapshot["source"] == SOURCE
        and snapshot["id"] == proof["id"]
        and root["type"] == "d"
        and not snapshot.get("incomplete")
        and root["summ"]["numFailed"] == 0
        and root["summ"]["files"] == 2
        and not root["summ"]["symlinks"]
        and re.fullmatch("[a-z0-9]+", root["obj"]),
        "Wrong source or incomplete snapshot",
    )
    require(
        not output.exists() and not output.is_symlink(),
        "Choose a new restore directory",
    )
    subprocess.run(["kopia", "restore", root["obj"], str(output)], check=True, env=env)
    for key, value in inspect_export(output, legacy=legacy).items():
        require(
            value == proof[key] == snapshot["tags"]["tag:" + key],
            "Snapshot verification failed",
        )


def capture(directory, first, output, *, legacy=False):
    tags = inspect_export(directory, datetime.now(UTC), legacy=legacy)
    require(digest(first) == tags["manifest"], "Generation changed during transfer")
    existing = matches(tags["generation"])
    if existing:
        # A previous Job can finish both snapshots but fail the metrics POST.
        # Restore the original pair again; never advance either timestamp.
        require(
            len(existing) == 1
            and existing[0].get("tags", {}).get("tag:manifest") == tags["manifest"],
            "Already captured a different or duplicate generation",
        )
        proof = read_proof(tags["generation"])
        verified = proof.get("verified")
        require(
            type(verified) is int
            and epoch(tags["utc"]) <= verified <= time.time()
            and proof == dict(tags, id=existing[0]["id"], verified=verified),
            "Conflicting capture proof",
        )
        verify(proof, output, legacy=legacy)
        return proof
    require(not matches(tags["generation"], "hermes-proof"), "Orphan capture proof")
    created = kopia(
        "snapshot",
        "create",
        "--force-hash=100",
        *(f"--tags={k}:{v}" for k, v in tags.items()),
        str(directory),
    )
    proof = dict(tags, id=created["id"])
    verify(proof, output, legacy=legacy)
    proof["verified"] = int(datetime.now(UTC).timestamp())
    # Keep the verification time in the mirrored repository, outside the export.
    path = output.with_name("proof.json")
    with path.open("x") as stream:
        json.dump(proof, stream)
    kopia(
        "snapshot",
        "create",
        "--force-hash=100",
        f"--tags=hermes-proof:{proof['generation']}",
        str(path),
    )
    require(read_proof(proof["generation"]) == proof, "Capture proof mismatch")
    return proof


def epoch(utc):
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    parsed = datetime.strptime(utc, fmt).replace(tzinfo=UTC)
    require(parsed.strftime(fmt) == utc and parsed.timestamp() > 0, "Invalid UTC time")
    return int(parsed.timestamp())


def report_export(proof):
    # Retry only telemetry, never create a second snapshot for a generation.
    body = f"home_ops_hermes_verified_export_timestamp_seconds {epoch(proof['utc'])}\n"
    for delay in (0, 2, 5):
        if delay:
            time.sleep(delay)
        try:
            with closing(
                http.client.HTTPConnection(
                    "victoria-metrics.platform-system.svc.cluster.local",
                    8428,
                    timeout=10,
                )
            ) as client:
                client.request("POST", "/api/v1/import/prometheus", body)
                status = client.getresponse().status
        except (OSError, http.client.HTTPException):
            continue
        if status == 204:
            return
        if status < 500 and status != 429:
            break
    raise ValueError("Failed to publish verified export time")


def check_receipt(proof, receipt, identity, upload_ms):
    fields = re.fullmatch(
        r"verified-utc (\S+)\nsnapshot-guid [1-9][0-9]*\n"
        r"snapshot-created-unix ([1-9][0-9]*)\nidentity-sha256 ([a-f0-9]{64})\n",
        receipt,
    )
    require(fields and fields[3] == identity, "Wrong mirror receipt or enrollment")
    require(
        type(proof["verified"]) is int
        and epoch(proof["utc"])
        <= proof["verified"]
        < int(fields[2])
        <= epoch(fields[1])
        and epoch(fields[1]) * 1000
        <= upload_ms
        <= datetime.now(UTC).timestamp() * 1000,
        "Expected export, verification, mirror freeze, check and upload in order",
    )


def stage_mirror(proof, file_id, enrollment, scratch):
    bucket = os.environ["B2_BUCKET"]
    require(re.fullmatch(r"[a-zA-Z0-9-]+", bucket), "Invalid bucket")
    approved = enrollment.read_bytes()
    # identity.sh writes the bucket immediately after the dataset line.
    lines = approved.split(b"\n")
    require(
        len(lines) > 2
        and lines[1] == b"bucket " + bucket.encode()
        and len(re.findall(rb"^[ \t]*bucket\b", approved, re.MULTILINE | re.I)) == 1,
        "Missing, duplicate or incorrect enrollment bucket",
    )
    control = "mirror-control/last-verified"
    versions = json.loads(
        subprocess.check_output(
            ["b2", "ls", "--versions", "--json", f"b2://{bucket}/mirror-control/"]
        )
    )
    uploads = [
        v["uploadTimestamp"]
        for v in versions
        if v.get("fileId") == file_id
        and v.get("fileName") == control
        and v.get("action") == "upload"
    ]
    require(
        len(uploads) == 1 and type(uploads[0]) is int, "Unknown mirror receipt version"
    )
    receipt = scratch / "receipt"
    subprocess.run(
        ["b2", "file", "download", "--no-progress", "b2id://" + file_id, receipt],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    raw = receipt.read_bytes()
    check_receipt(proof, raw.decode(), hashlib.sha256(approved).hexdigest(), uploads[0])
    asof = datetime.fromtimestamp(uploads[0] / 1000, UTC).isoformat(
        timespec="milliseconds"
    )
    history = f"history:{bucket}/"
    # Do not inherit a configured prefix, filters or a different historical time.
    env = {
        "PATH": os.environ["PATH"],
        "RCLONE_CONFIG_HISTORY_TYPE": "b2",
        "RCLONE_CONFIG_HISTORY_ACCOUNT": os.environ["RCLONE_CONFIG_REPLICA_ACCOUNT"],
        "RCLONE_CONFIG_HISTORY_KEY": os.environ["RCLONE_CONFIG_REPLICA_KEY"],
        "RCLONE_CONFIG_HISTORY_VERSION_AT": asof,
    }
    client = ["rclone", "--config=/dev/null"]
    for path, expected in [
        (control, raw),
        ("mirror-control/enrollment", approved),
    ]:
        require(
            subprocess.check_output([*client, "cat", history + path], env=env)
            == expected,
            "Historical mirror identity mismatch",
        )
    repo = scratch / "workstations"
    subprocess.run(
        [*client, "copy", history + "workstations", repo, "--immutable"],
        env=env,
        check=True,
    )
    expected = re.findall(
        r"^([a-f0-9]{64})  workstations/kopia[.]repository$",
        approved.decode(),
        re.MULTILINE,
    )
    require(
        expected == [digest(repo / "kopia.repository")], "Wrong workstation repository"
    )
    # S3 uses raw blob IDs. Kopia's flat filesystem backend expects the
    # completed-blob suffix even with --flat. Never rename remote objects.
    reader = scratch / "flat"
    reader.mkdir(mode=0o700)
    for blob in repo.iterdir():
        require(stat.S_ISREG(blob.lstat().st_mode), "Unexpected repository layout")
        os.link(blob, reader / (blob.name + ".f"))
    return reader


def verify_mirror(proof, file_id, enrollment, output, *, legacy=False):
    require(
        not output.exists() and not output.is_symlink(),
        "Choose a new restore directory",
    )
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        scratch = Path(tmp)
        repo = stage_mirror(proof, file_id, enrollment, scratch)
        env = {
            "PATH": os.environ["PATH"],
            "HOME": tmp,
            "KOPIA_PASSWORD": os.environ["KOPIA_PASSWORD"],
            "KOPIA_CONFIG_PATH": str(scratch / "reader.config"),
            "KOPIA_CACHE_DIRECTORY": str(scratch / "cache"),
            "KOPIA_CHECK_FOR_UPDATES": "false",
            "KOPIA_PERSIST_CREDENTIALS_ON_CONNECT": "false",
        }
        subprocess.run(
            [
                "kopia",
                "repository",
                "connect",
                "filesystem",
                "--flat",
                "--readonly",
                "--no-enable-actions",
                "--path",
                repo,
            ],
            env=env,
            check=True,
        )
        stored = read_proof(proof["generation"], env=env)
        require(
            stored == proof and type(stored["verified"]) is int, "Stored proof mismatch"
        )
        verify(proof, output, env=env, legacy=legacy)


if __name__ == "__main__":
    if sys.argv[1:] == ["capture"]:
        version = os.environ.get("HERMES_CAPTURE_FORMAT", "2")
        require(version in ("1", "2"), "Unknown capture format")
        if version == "1":
            print("Legacy capture: no source inventory", file=sys.stderr)
        proof = capture(
            Path("/work/export"),
            Path("/first.json"),
            Path("/work/verify"),
            legacy=version == "1",
        )
        print(json.dumps(proof), flush=True)
        report_export(proof)
    elif len(sys.argv) == 3 and sys.argv[1] == "read-proof":
        print(json.dumps(read_proof(sys.argv[2])))
    elif len(sys.argv) == 6 and sys.argv[1] in (
        "verify-mirror",
        "verify-legacy-mirror",
    ):
        os.umask(0o077)
        legacy = sys.argv[1] == "verify-legacy-mirror"
        try:
            evidence, file_id, enrollment, output = sys.argv[2:]
            verify_mirror(
                json.loads(
                    Path(evidence).read_bytes(), object_pairs_hook=unique_mapping
                ),
                file_id,
                Path(enrollment),
                Path(output),
                legacy=legacy,
            )
        except (
            OSError,
            KeyError,
            TypeError,
            ValueError,
            OverflowError,
            subprocess.SubprocessError,
        ) as error:
            sys.exit(
                f"Mirror not verified ({type(error).__name__}). Check receipt, enrollment, proof and staging."
            )
        if legacy:
            print("Restored legacy bytes only; no source inventory or V2 coverage")
        else:
            print("Verified the exact generation in the selected mirror")
    else:
        sys.exit(
            "Use capture, read-proof GENERATION or verify[-legacy]-mirror PROOF RECEIPT_ID ENROLLMENT NEW_DIRECTORY"
        )
