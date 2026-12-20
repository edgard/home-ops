"""Preserve evidence for each backup and enrolled workstation across later successes."""

import hashlib
import io
import json
import runpy
import subprocess
import tarfile
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest
import yaml


@pytest.fixture
def checks(repo_root):
    return runpy.run_path(
        str(repo_root / "apps/backup-system/backup-checks/scripts/coverage.py")
    )


def test_velero_namespace_enrollment(repo_root, checks, tmp_path):
    apps = repo_root / "apps/backup-system"
    schedules = yaml.safe_load((apps / "velero/values.yaml").read_text())["schedules"]
    enrolled = set(checks["NAMESPACES"])
    for name in ("daily", "monthly"):
        assert set(schedules[name]["template"]["includedNamespaces"]) == enrolled, (
            f"{name}: Velero schedule and runtime coverage namespaces differ"
        )
    defaults = yaml.safe_load(
        (repo_root / "ansible/roles/platform/defaults/main.yml").read_text()
    )
    assert enrolled <= set(defaults["platform_bootstrap_namespaces"]), (
        "every enrolled namespace needs the recovery writer fence"
    )

    # B2 compares these exact bytes with an independently approved enrollment.
    identity = (apps / "backup-store/scripts/identity.sh").read_text()
    expected = ["dataset dpool/backups 123", "bucket example"]
    repos = ["workstations", *(f"velero/kopia/{ns}" for ns in sorted(enrolled))]
    for repo in repos:
        descriptor = tmp_path / repo / "kopia.repository"
        descriptor.parent.mkdir(parents=True)
        descriptor.write_bytes(repo.encode())
        digest = hashlib.sha256(descriptor.read_bytes()).hexdigest()
        expected.append(f"{digest}  {repo}/kopia.repository")
    result = subprocess.run(
        ["sh", "-s", "--", str(tmp_path), "123", "example"],
        input=identity,
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )
    assert result.stdout == "\n".join(expected) + "\n", (
        "B2 repository enrollment differs"
    )


def test_exact_upload_identity_and_completion(checks):
    backup = {"metadata": {"name": "daily", "uid": "b1"}}
    required = {("selfhosted", "app", "p1")}
    upload = {
        "metadata": {
            "name": "upload",
            "labels": {
                "velero.io/backup-name": "daily",
                "velero.io/backup-uid": "b1",
                "velero.io/pvc-uid": "p1",
            },
        },
        "spec": {
            "sourceNamespace": "selfhosted",
            "sourcePVC": "app",
            "backupStorageLocation": "homelab",
            "snapshotType": "CSI",
            "csiSnapshot": {
                "driver": "zfs.csi.openebs.io",
                "storageClass": "zfs-appdata",
            },
        },
        "status": {"phase": "Completed", "snapshotID": "real-data"},
    }
    check = checks["check_uploads"]
    check(backup, [upload], required)
    for uploads in ([], [upload, upload]):
        with pytest.raises(ValueError):
            check(backup, uploads, required)
    for path, value in (
        (("metadata", "labels", "velero.io/pvc-uid"), "old-uid"),
        (("metadata", "labels", "velero.io/backup-uid"), "other-backup"),
        (("spec", "sourcePVC"), "another-claim"),
        (("status", "snapshotID"), ""),
        (("status", "phase"), "Failed"),
    ):
        changed = deepcopy(upload)
        target = changed
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        with pytest.raises(ValueError):
            check(backup, [changed], required)


def test_missing_or_partial_run_survives_later_success(checks):
    now = datetime(2026, 12, 5, 9, tzinfo=UTC)
    schedule = {
        "metadata": {
            "name": "velero-daily",
            "creationTimestamp": "2026-11-25T10:00:00Z",
        },
        "spec": {
            "schedule": "CRON_TZ=Europe/Warsaw 0 1 2-31 * *",
            "template": {"ttl": "72h0m0s"},
        },
    }

    def backup(day, phase="Completed", manual=False):
        name = (
            f"velero-daily-202612{day:02d}010002" if not manual else "operator-backup"
        )
        return name, {
            "metadata": {
                "name": name,
                "creationTimestamp": f"2026-12-{day:02d}T00:00:03Z",
                "labels": {"velero.io/schedule-name": "velero-daily"},
            },
            "status": {
                "phase": phase,
                "completionTimestamp": f"2026-12-{day:02d}T00:30:00Z",
            },
        }

    backups = dict(
        [
            backup(1, "Failed"),
            backup(3, "PartiallyFailed"),
            backup(4, manual=True),
            backup(5),
        ]
    )
    selected, issues = checks["inspect_schedule"](schedule, backups, backups, now)
    assert len(selected) == 2
    messages = "\n".join(issues)
    assert (
        "PartiallyFailed" in messages
        and "missed scheduled slots 2026-12-04" in messages
    )
    assert "20261201010002" not in messages and "2026-12-02" not in messages
    backups = dict(backup(day) for day in (3, 4, 5))
    assert not checks["inspect_schedule"](schedule, backups, {}, now)[1]
    delayed = "velero-daily-20261205080002"
    for name in (delayed, "operator-backup"):
        _, run = backup(5, "InProgress")
        run["metadata"].update(name=name, creationTimestamp="2026-12-05T07:00:03Z")
        live = {k: v for k, v in backups.items() if "20261205" not in k}
        live[name] = run
        _, issues = checks["inspect_schedule"](schedule, live, live, now)
        assert len(issues) == 1
        assert (delayed if name == delayed else "missed scheduled slots") in issues[0]

        run["status"].update(
            phase="Completed", completionTimestamp="2026-12-05T07:20:00Z"
        )
        selected, issues = checks["inspect_schedule"](schedule, live, live, now)
        assert name in selected and len(issues) == 1
        assert ("deadline" if name == delayed else "missed scheduled slots") in issues[
            0
        ]

    monthly = deepcopy(schedule)
    monthly["metadata"].update(
        name="velero-monthly", creationTimestamp="2026-12-02T00:00:00Z"
    )
    monthly["spec"]["schedule"] = "CRON_TZ=Europe/Warsaw 0 1 1 * *"
    assert not checks["inspect_schedule"](monthly, {}, {}, now)[1]


def test_durable_archive_preserves_deleted_claim_and_original_upload(checks, tmp_path):
    file = tmp_path / "backup.tar.gz"
    claim = {"metadata": {"namespace": "media", "name": "deleted", "uid": "original"}}
    owned = {"metadata": {"labels": {"velero.io/backup-name": "backup"}}}
    members = {
        "resources/persistentvolumeclaims/namespaces/media/deleted.json": claim,
        "resources/persistentvolumeclaims/v1-preferredversion/namespaces/media/deleted.json": claim,
        "resources/datauploads.velero.io/namespaces/backup-system/upload.json": owned,
        "resources/datauploads.velero.io/namespaces/backup-system/unrelated.json": {
            "metadata": {"labels": {"velero.io/backup-name": "other"}}
        },
    }
    with tarfile.open(file, "w:gz") as archive:
        for path, record in members.items():
            content = json.dumps(record).encode()
            member = tarfile.TarInfo(path)
            member.size = len(content)
            archive.addfile(member, io.BytesIO(content))
    assert checks["archived_resources"](file, "backup") == ([claim], [owned])


def test_each_workstation_requires_its_own_fresh_success(checks):
    now = datetime(2026, 12, 5, 9, tzinfo=UTC)
    mac = {
        "source": {
            "userName": "documents",
            "host": "mac",
            "path": "/Users/example/Documents",
        },
        "endTime": now.isoformat(),
        "rootEntry": {"obj": "root", "summ": {"numFailed": 0}},
    }
    win = deepcopy(mac)
    win["source"].update(host="pc", path=r"C:\Users\example\Documents")
    expected = [
        f"documents@{s['source']['host']}:{s['source']['path']}" for s in (mac, win)
    ]
    check = checks["check_workstations"]
    check(expected, [mac, win], now)
    for snapshots in (
        [mac],
        [mac, dict(win, endTime=(now - timedelta(days=3)).isoformat())],
        [mac, dict(win, rootEntry={"obj": "root", "summ": {"numFailed": 1}})],
    ):
        with pytest.raises(ValueError, match="documents@pc"):
            check(expected, snapshots, now)
