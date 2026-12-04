"""GitOps and ExternalSecret reconciliation predicates."""

from datetime import datetime


def platform_root_ready(resource, revision):
    sync = resource.get("status", {}).get("sync", {})
    revisions = sync.get("revisions", [])
    return (
        sync.get("status") == "Synced"
        and bool(revisions)
        and len(revisions) == len(resource.get("spec", {}).get("sources", []))
        and all(item == revision for item in revisions)
    )


def platform_secret_sources_present(resources, manifests):
    """Wait for Argo to install the intended provider and field mappings before forcing."""
    live = {(r["metadata"]["namespace"], r["metadata"]["name"]): r for r in resources}

    def sources(resource):
        spec = resource["spec"]
        return (
            spec.get("secretStoreRef"),
            spec.get("target", {}).get("name"),
            {
                (
                    field["secretKey"],
                    field["remoteRef"]["key"],
                    field["remoteRef"].get("property"),
                )
                for field in spec.get("data", [])
            },
        )

    for manifest in manifests:
        name = (manifest["metadata"]["namespace"], manifest["metadata"]["name"])
        if name not in live or sources(live[name]) != sources(manifest):
            return False
    return True


def platform_secret_ready(resource, patched, after_epoch):
    status = resource.get("status", {})
    previous = patched.get("status", {}).get("syncedResourceVersion")
    if (
        resource["metadata"]["uid"] != patched["metadata"]["uid"]
        or resource["metadata"]["generation"] != patched["metadata"]["generation"]
        or resource["metadata"].get("annotations", {}).get("force-sync")
        != patched["metadata"]["annotations"]["force-sync"]
        or not status.get("syncedResourceVersion")
        or status["syncedResourceVersion"] == previous
    ):
        return False
    if not any(
        item.get("type") == "Ready" and item.get("status") == "True"
        for item in status.get("conditions", [])
    ):
        return False
    try:
        return datetime.fromisoformat(
            status["refreshTime"].replace("Z", "+00:00")
        ).timestamp() >= float(after_epoch)
    except KeyError, TypeError, ValueError:
        return False


def platform_owned_applications(resources, appset_uid):
    return [
        item["metadata"]["name"]
        for item in resources
        if any(
            owner.get("uid") == appset_uid
            for owner in item["metadata"].get("ownerReferences", [])
        )
    ]


class FilterModule:
    def filters(self):
        return {
            "platform_root_ready": platform_root_ready,
            "platform_secret_sources_present": platform_secret_sources_present,
            "platform_secret_ready": platform_secret_ready,
            "platform_owned_applications": platform_owned_applications,
        }
