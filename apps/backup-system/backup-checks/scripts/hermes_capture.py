"""Verify one guest export against the local or receipt-pinned Kopia repository."""

import hashlib
import json
import re
import sqlite3
import stat
import subprocess
import sys
import tempfile
import zipfile
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

SOURCE = {"host": "hermes", "userName": "documents", "path": "/work/export"}
MAX_BYTES = 256 * 1024**2


DATABASES = {"state.db", "memory_store.db", "response_store.db"}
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
    return str(path) in DATABASES | {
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


def check_contents(name, data):
    require(not SENSITIVE.search(data), "Possible credential in export")
    if name == "cron/jobs.json":
        jobs = json.loads(data)["jobs"]
        require(
            isinstance(jobs, list) and all(job["enabled"] is False for job in jobs),
            "Unpaused schedule",
        )
    if name in DATABASES:
        require(data.startswith(b"SQLite format 3\0"), "Missing SQLite contents")
        with tempfile.TemporaryDirectory() as scratch:
            database = Path(scratch) / name
            database.write_bytes(data)
            uri = database.as_uri() + "?mode=ro&immutable=1"
            with closing(sqlite3.connect(uri, uri=True)) as connection:
                require(
                    connection.execute("PRAGMA quick_check").fetchall() == [("ok",)],
                    "Broken SQLite snapshot",
                )


def inspect_export(directory, now=None):
    archive = directory / "export.zip"
    manifest = directory / "manifest.json"
    require(
        set(directory.iterdir()) == {archive, manifest}
        and all(p.is_file() and not p.is_symlink() for p in (archive, manifest))
        and manifest.stat().st_size <= 1024,
        "Expected an export and its manifest",
    )
    data = json.loads(manifest.read_bytes())
    require(
        set(data) == {"generation", "utc", "bytes", "sha256"}
        and re.fullmatch("[a-f0-9]{32}", data["generation"])
        and 0 < archive.stat().st_size == data["bytes"] <= MAX_BYTES
        and digest(archive) == data["sha256"],
        "Invalid export or checksum",
    )
    captured = datetime.strptime(data["utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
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
            check_contents(entry.filename, z.read(entry))
    return {
        "generation": data["generation"],
        "utc": data["utc"],
        "manifest": digest(manifest),
    }


def kopia(*args):
    return json.loads(subprocess.check_output(["kopia", *args, "--json"]))


def matches(generation, tag="generation"):
    require(re.fullmatch("[a-f0-9]{32}", generation), "Invalid generation")
    return kopia(
        "snapshot",
        "list",
        "--all",
        "--show-identical",
        "--incomplete",
        f"--tags={tag}:{generation}",
    )


def read_proof(generation):
    snapshots = matches(generation, "hermes-proof")
    require(len(snapshots) == 1, "Missing or duplicate capture proof")
    snapshot = snapshots[0]
    root = snapshot["rootEntry"]
    require(
        snapshot["source"] == dict(SOURCE, path="/work/proof.json")
        and not snapshot.get("incomplete")
        and root["type"] == "f"
        and 0 < root["size"] <= 1024
        and re.fullmatch("[a-z0-9]+", root["obj"]),
        "Invalid capture proof snapshot",
    )
    proof = json.loads(subprocess.check_output(["kopia", "show", root["obj"]]))
    require(proof["generation"] == generation, "Wrong proof generation")
    return proof


def verify(proof, output):
    snapshots = matches(proof["generation"])
    require(len(snapshots) == 1, "Missing or duplicate generation")
    snapshot = snapshots[0]
    root = snapshot["rootEntry"]
    require(
        snapshot["source"] == SOURCE
        and snapshot["id"] == proof["id"]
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
    subprocess.run(["kopia", "restore", root["obj"], str(output)], check=True)
    for key, value in inspect_export(output).items():
        require(
            value == proof[key] == snapshot["tags"]["tag:" + key],
            "Snapshot verification failed",
        )


def capture(directory, first, output):
    tags = inspect_export(directory, datetime.now(UTC))
    require(digest(first) == tags["manifest"], "Generation changed during transfer")
    require(not matches(tags["generation"]), "Already captured this generation")
    created = kopia(
        "snapshot",
        "create",
        "--force-hash=100",
        *(f"--tags={k}:{v}" for k, v in tags.items()),
        str(directory),
    )
    proof = dict(tags, id=created["id"])
    verify(proof, output)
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


def verify_mirror(proof, receipt, output):
    freezes = re.findall(r"^snapshot-created-unix ([0-9]+)$", receipt, re.MULTILINE)
    require(
        len(freezes) == 1
        and proof["verified"] < int(freezes[0]) <= datetime.now(UTC).timestamp(),
        "Mirror freeze must follow the verified local capture",
    )
    verify(proof, output)


if __name__ == "__main__":
    if sys.argv[1:] == ["capture"]:
        print(
            json.dumps(
                capture(Path("/work/export"), Path("/first.json"), Path("/work/verify"))
            )
        )
    elif len(sys.argv) == 3 and sys.argv[1] == "read-proof":
        print(json.dumps(read_proof(sys.argv[2])))
    elif len(sys.argv) == 5 and sys.argv[1] == "verify-mirror":
        evidence, receipt, output = map(Path, sys.argv[2:])
        verify_mirror(json.loads(evidence.read_bytes()), receipt.read_text(), output)
        print("Verified the exact generation in the selected mirror")
    else:
        sys.exit(
            "Use capture, read-proof GENERATION or verify-mirror PROOF RECEIPT NEW_DIRECTORY"
        )
