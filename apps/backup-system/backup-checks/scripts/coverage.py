import json
import re
import ssl
import sys
import tarfile
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

NAMESPACES = ("home-automation", "media", "platform-system", "selfhosted")
VELERO = "/apis/velero.io/v1/namespaces/backup-system/"
UPLOADS = "/apis/velero.io/v2alpha1/namespaces/backup-system/datauploads"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def get(path, **query):
    api = Path("/run/api")
    url = "https://kubernetes.default.svc" + path
    if query:
        url += "?" + urlencode(query)
    request = Request(
        url, headers={"Authorization": "Bearer " + (api / "token").read_text().strip()}
    )
    with urlopen(
        request, timeout=30, context=ssl.create_default_context(cafile=api / "ca.crt")
    ) as response:
        return json.load(response)


def check_workstations(expected, snapshots, now):
    require(
        isinstance(expected, list)
        and expected
        and all(
            isinstance(s, str) and s.startswith("documents@") and ":" in s
            for s in expected
        )
        and len(set(expected)) == len(expected),
        "invalid expected_sources roster",
    )
    fresh = set()
    for snap in snapshots:
        source = snap["source"]
        identity = f"{source['userName']}@{source['host']}:{source['path']}"
        root = snap["rootEntry"]
        age = now - datetime.fromisoformat(snap["endTime"])
        if (
            root.get("obj")
            and root["summ"]["numFailed"] == 0
            and not snap.get("incomplete")
            and timedelta(0) <= age <= timedelta(days=2)
        ):
            fresh.add(identity)
    missing = set(expected) - fresh
    require(
        not missing,
        "missing, unsuccessful or stale workstation snapshots: "
        + ", ".join(sorted(missing)),
    )
    print(
        f"{len(expected)} expected workstation sources have a recent complete snapshot"
    )


def claim_key(claim):
    meta = claim["metadata"]
    return (meta["namespace"], meta["name"], meta["uid"])


def eligible(claim):
    return (
        claim["metadata"]["namespace"] in NAMESPACES
        and claim["status"].get("phase") == "Bound"
        and claim["spec"].get("storageClassName") == "zfs-appdata"
    )


def check_uploads(backup, uploads, required):
    name = backup["metadata"]["name"]
    actual = Counter()
    for upload in uploads:
        labels = upload["metadata"]["labels"]
        spec, result = upload["spec"], upload["status"]
        claim = (
            spec["sourceNamespace"],
            spec["sourcePVC"],
            labels["velero.io/pvc-uid"],
        )
        require(
            labels["velero.io/backup-name"] == name
            and labels["velero.io/backup-uid"] == backup["metadata"]["uid"]
            and spec["backupStorageLocation"] == "homelab"
            and spec["snapshotType"] == "CSI"
            and spec["csiSnapshot"]["driver"] == "zfs.csi.openebs.io"
            and spec["csiSnapshot"]["storageClass"] == "zfs-appdata"
            and result.get("phase") == "Completed"
            and result.get("snapshotID"),
            f"{name}: invalid upload for {claim[:2]}",
        )
        actual[claim] += 1
    require(
        actual and all(n == 1 for n in actual.values()),
        f"{name}: empty or duplicate DataUploads",
    )
    missing, extra = required - actual.keys(), actual.keys() - required
    require(
        not missing and not extra,
        f"{name}: missing={sorted(missing)}, unexpected={sorted(extra)}",
    )
    return {
        u["metadata"]["name"]: (
            u["spec"]["sourceNamespace"],
            u["spec"]["sourcePVC"],
            u["metadata"]["labels"]["velero.io/pvc-uid"],
            u["status"]["snapshotID"],
        )
        for u in uploads
    }


def archived_resources(file, name):
    claims, uploads = [], []
    with tarfile.open(file, "r:gz") as archive:
        for member in archive:
            # The pinned Velero format also writes a version-qualified duplicate.
            parts = member.name.removeprefix("./").split("/")
            if not (
                member.isfile()
                and len(parts) == 5
                and parts[0] == "resources"
                and parts[2] == "namespaces"
            ):
                continue
            if parts[1] == "persistentvolumeclaims" and parts[3] in NAMESPACES:
                claims.append(json.load(archive.extractfile(member)))
            if parts[1] == "datauploads.velero.io" and parts[3] == "backup-system":
                upload = json.load(archive.extractfile(member))
                if upload["metadata"]["labels"].get("velero.io/backup-name") == name:
                    uploads.append(upload)
    return claims, uploads


def schedule_window(schedule, now):
    cfg = schedule["spec"]
    tz, minute, hour, days, month, weekday = cfg["schedule"].split()
    require(
        tz.startswith("CRON_TZ=") and month == weekday == "*",
        "unsupported Velero schedule",
    )
    zone = ZoneInfo(tz.split("=", 1)[1])
    first, _, last = days.partition("-")
    allowed = range(1, 32) if days == "*" else range(int(first), int(last or first) + 1)
    duration = re.fullmatch(
        r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", cfg["template"]["ttl"]
    )
    require(duration and duration[0], "unexpected Velero TTL")
    h, m, s = (int(value or 0) for value in duration.groups())
    ttl = timedelta(hours=h, minutes=m, seconds=s)
    start = max(
        datetime.fromisoformat(schedule["metadata"]["creationTimestamp"]), now - ttl
    )
    date = start.astimezone(zone).replace(
        hour=int(hour), minute=int(minute), second=0, microsecond=0
    )
    due = set()
    while date <= now:
        if date > start and date.day in allowed:
            due.add(date)
        date += timedelta(days=1)
    return zone, int(hour), int(minute), ttl, due


def original_time(backup):
    return datetime.fromisoformat(backup["metadata"]["creationTimestamp"])


def slot_for(backup, schedule, zone, hour, minute):
    name = backup["metadata"]["name"]
    timestamp = name.removeprefix(schedule + "-")
    if not name.startswith(schedule + "-") or not re.fullmatch(r"\d{14}", timestamp):
        return None
    created = original_time(backup)
    # The controller formats its own clock. k8tz gives it Warsaw time, while
    # an unmodified official container uses UTC. API admission can take seconds.
    try:
        clock = datetime.strptime(timestamp, "%Y%m%d%H%M%S")
    except ValueError:
        return None
    if all(
        abs((clock - created.astimezone(z).replace(tzinfo=None)).total_seconds()) > 300
        for z in (UTC, zone)
    ):
        return None
    local = created.astimezone(zone)
    slot = local.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return slot if local >= slot else slot - timedelta(days=1)


def inspect_schedule(schedule, copies, live, now):
    name = schedule["metadata"]["name"]
    zone, hour, minute, ttl, due = schedule_window(schedule, now)
    require(not schedule["spec"].get("paused"), f"{name} is paused")
    issues, completed, seen = [], {}, set()
    for key in copies.keys() | live.keys():
        backup = copies.get(key, live.get(key))
        if backup["metadata"].get("labels", {}).get("velero.io/schedule-name") != name:
            continue
        status = backup.get("status") or {}
        expiration = (
            datetime.fromisoformat(status["expiration"])
            if status.get("expiration")
            else original_time(backup) + ttl
        )
        if expiration <= now:
            continue
        slot = slot_for(backup, name, zone, hour, minute)
        seen.add(slot)
        deadline = (slot or original_time(backup)).astimezone(UTC) + timedelta(hours=6)
        records = [b for b in (copies.get(key), live.get(key)) if b]
        phases = {b.get("status", {}).get("phase", "New") for b in records}
        if (
            phases == {"Completed"}
            and key in copies
            and not any(b.get("status", {}).get("errors") for b in records)
        ):
            completed[key] = backup
            finished = status.get("completionTimestamp")
            if not finished or datetime.fromisoformat(finished) > deadline:
                issues.append(f"{key}: no archived completion by deadline {deadline}")
        elif (
            phases
            & {
                "Completed",
                "Failed",
                "FailedValidation",
                "PartiallyFailed",
                "Deleting",
            }
            or now >= deadline
        ):
            issues.append(
                f"{key}: phases={sorted(phases)}, archived metadata present={key in copies}"
            )
    missing = sorted(d for d in due - seen if now - d >= timedelta(hours=6))
    if missing:
        issues.append(
            f"{name}: missed scheduled slots "
            + ", ".join(d.date().isoformat() for d in missing)
        )
    return completed, issues


def stored_backups():
    return {
        p.parent.name: json.loads(p.read_bytes())
        for p in Path("/work/catalog").glob("*/velero-backup.json")
    }


def select_archives(now):
    files = []
    for name, backup in stored_backups().items():
        status = backup.get("status") or {}
        if (
            backup["metadata"].get("labels", {}).get("velero.io/schedule-name")
            in ("velero-daily", "velero-monthly")
            and status.get("phase") == "Completed"
            and (
                not status.get("expiration")
                or datetime.fromisoformat(status["expiration"]) > now
            )
        ):
            require(
                re.fullmatch(r"[a-z0-9][a-z0-9.-]*", name)
                and name == backup["metadata"]["name"],
                "invalid archived Backup name",
            )
            files.append(f"{name}/{name}.tar.gz\n")
    Path("/work/archives").write_text("".join(sorted(files)))


def check_velero(now):
    root = Path("/work/catalog")
    stored = stored_backups()
    live = {b["metadata"]["name"]: b for b in get(VELERO + "backups")["items"]}
    claims = get("/api/v1/persistentvolumeclaims")["items"]
    current_uploads = defaultdict(list)
    for u in get(UPLOADS)["items"]:
        current_uploads[
            u["metadata"].get("labels", {}).get("velero.io/backup-name")
        ].append(u)
    selected, issues = {}, []
    for schedule in ("velero-daily", "velero-monthly"):
        completed, gaps = inspect_schedule(
            get(VELERO + "schedules/" + schedule), stored, live, now
        )
        selected.update(completed)
        issues.extend(gaps)
    for name, backup in sorted(selected.items()):
        try:
            require(
                backup["metadata"]["name"] == name
                and backup["spec"]["storageLocation"] == "homelab",
                f"{name}: wrong catalog",
            )
            archived_claims, archived_uploads = archived_resources(
                root / name / (name + ".tar.gz"), name
            )
            required = {claim_key(c) for c in archived_claims if eligible(c)}
            seen_claims = {claim_key(c) for c in archived_claims}
            start = datetime.fromisoformat(backup["status"]["startTimestamp"])
            # A surviving PVC missing entirely from the archive cannot hide a missed upload.
            require(
                not (
                    omitted := {
                        claim_key(c)
                        for c in claims
                        if eligible(c)
                        and datetime.fromisoformat(c["metadata"]["creationTimestamp"])
                        <= start
                    }
                    - seen_claims
                ),
                f"{name}: eligible PVCs missing from archive: {sorted(omitted)}",
            )
            evidence = check_uploads(backup, archived_uploads, required)
            # BSL sync can recreate a Backup with a new API UID and no DataUpload CRs.
            # Check every remaining live CR against the original durable record.
            for upload in current_uploads[name]:
                claim = (
                    upload["spec"]["sourceNamespace"],
                    upload["spec"]["sourcePVC"],
                    upload["metadata"]["labels"]["velero.io/pvc-uid"],
                )
                require(
                    check_uploads(backup, [upload], {claim}).items()
                    <= evidence.items(),
                    f"{name}: live DataUpload differs from archive",
                )
        except (ValueError, KeyError, OSError, tarfile.TarError) as error:
            issues.append(f"{name}: {error}")
    require(not issues, "\n".join(issues))
    print(
        f"Verified {len(selected)} retained Velero backup catalogs and all due scheduled slots"
    )


if __name__ == "__main__":
    now = datetime.now(UTC)
    if sys.argv[1] == "workstations":
        check_workstations(
            json.loads(Path("/roster/sources.json").read_text()),
            json.loads(Path("/work/snapshots.json").read_text()),
            now,
        )
    elif sys.argv[1] == "select-archives":
        select_archives(now)
    elif sys.argv[1] == "velero":
        check_velero(now)
    else:
        sys.exit("unknown coverage check")
