"""Fence live and desired Forgejo workloads during cold recovery."""

CREDENTIALS = "forgejo-runner-credentials"


def references_registration(value):
    # Match the Secret name at any depth, including projections and CSI refs.
    if isinstance(value, dict):
        return any(references_registration(item) for item in value.values())
    if isinstance(value, list):
        return any(references_registration(item) for item in value)
    return value == CREDENTIALS


def template_conflict(obj):
    spec = obj["spec"]
    if obj["kind"] == "CronJob":
        spec = spec["jobTemplate"]["spec"]
    template = obj if obj["kind"] == "Pod" else spec.get("template")
    # A ReplicationController can omit its template. Never assume it is idle.
    if not template or not template.get("spec", {}).get("containers"):
        return True
    for meta in (obj["metadata"], template.get("metadata", {})):
        if (
            meta.get("name", "").startswith("forgejo-runner")
            or "forgejo-runner" in meta.get("labels", {}).values()
        ):
            return True

    # A renamed poller can still use the runner image, binary or registration.
    pod = template["spec"]
    if references_registration(pod):
        return True
    for volume in pod.get("volumes", []):
        if volume.get("persistentVolumeClaim", {}).get("claimName") == "forgejo":
            return True
    for group in ("containers", "initContainers", "ephemeralContainers"):
        for container in pod.get(group, []):
            command = container.get("command", []) + container.get("args", [])
            image = container.get("image", "")
            if (
                not image
                or "forgejo/runner" in image
                or "forgejo-runner" in " ".join([image, *command])
            ):
                return True
    return False


def forgejo_idle(results):
    for result in results:
        for obj in result["resources"]:
            kind, status = obj["kind"], obj.get("status", {})
            if kind == "Pod" and status.get("phase") in ("Succeeded", "Failed"):
                continue
            if kind == "Job" and any(
                c["type"] in ("Complete", "Failed") and c["status"] == "True"
                for c in status.get("conditions", [])
            ):
                continue
            if template_conflict(obj):
                return False
    return True


def forgejo_revisions(resources, expected, uid, repo, revision):
    """The chart has its own revision. Both Git inputs must match the export."""
    seen = set()
    for app in resources:
        spec, meta = app["spec"], app["metadata"]
        if spec["destination"].get("namespace") != "selfhosted":
            continue
        name = meta["name"]
        sources = spec.get("sources", [])
        sync = app.get("status", {}).get("sync", {})
        revisions = sync.get("revisions", [])
        if (
            meta.get("deletionTimestamp")
            or not any(o.get("uid") == uid for o in meta.get("ownerReferences", []))
            or len(sources) != 3
            or sources[1].get("ref") != "values"
            or sources[2].get("path") != f"apps/selfhosted/{name}"
            or any(
                s.get("repoURL") != repo or s.get("targetRevision") != "master"
                for s in sources[1:]
            )
            or sync.get("status") != "Synced"
            or revisions[1:] != [revision, revision]
        ):
            return False
        seen.add(name)
    return bool(expected) and seen == set(expected)


class FilterModule:
    def filters(self):
        return {
            "platform_forgejo_idle": forgejo_idle,
            "platform_forgejo_revisions": forgejo_revisions,
        }
