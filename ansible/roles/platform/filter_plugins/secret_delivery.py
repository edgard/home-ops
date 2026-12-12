"""GitOps and ExternalSecret reconciliation predicates."""

from base64 import b64decode
from binascii import Error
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


def platform_target(resource):
    spec = resource["spec"]
    target = spec.get("target", {})
    template = target.get("template", {})
    return {
        "name": target.get("name") or resource["metadata"]["name"],
        "keys": list(
            template.get("data") or [item["secretKey"] for item in spec.get("data", [])]
        ),
    }


def intent(resource):
    spec = resource["spec"]
    fields = {}
    if spec.get("dataFrom") or not spec.get("data"):
        return None
    for field in spec["data"]:
        key = field["secretKey"]
        if key in fields or set(field) != {"secretKey", "remoteRef"}:
            return None
        fields[key] = {
            "conversionStrategy": "Default",
            "decodingStrategy": "None",
            "metadataPolicy": "None",
        } | field["remoteRef"]
    target = {"creationPolicy": "Owner", "deletionPolicy": "Retain"} | spec.get(
        "target", {}
    )
    target["name"] = platform_target(resource)["name"]
    template = target.get("template")
    if template:
        if (
            not template.get("data")
            or template.get("templateFrom")
            or template.get("mergePolicy", "Replace") != "Replace"
        ):
            return None
        target["template"] = {
            "engineVersion": "v2",
            "mergePolicy": "Replace",
        } | template
    return spec["secretStoreRef"], target, fields


def platform_secret_sources_present(resources, manifests):
    live = {(r["metadata"]["namespace"], r["metadata"]["name"]): r for r in resources}
    for manifest in manifests:
        name = (manifest["metadata"]["namespace"], manifest["metadata"]["name"])
        expected = intent(manifest)
        if expected is None or name not in live or intent(live[name]) != expected:
            return False
    return True


def platform_populated(resource, keys):
    try:
        return bool(keys) and all(
            b64decode(resource["data"][key], validate=True) for key in keys
        )
    except Error, KeyError, TypeError, ValueError:
        return False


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


def platform_children_ready(resources, appset_uid, expected):
    owned = {
        item["metadata"]["name"]
        for item in resources
        if any(
            owner.get("uid") == appset_uid
            for owner in item["metadata"].get("ownerReferences", [])
        )
    }
    return bool(expected) and owned.issuperset(expected)


class FilterModule:
    def filters(self):
        return {
            "platform_target": platform_target,
            "platform_populated": platform_populated,
            "platform_root_ready": platform_root_ready,
            "platform_secret_sources_present": platform_secret_sources_present,
            "platform_secret_ready": platform_secret_ready,
            "platform_children_ready": platform_children_ready,
        }
