from datetime import datetime, timezone

import pytest


@pytest.fixture
def delivery(module_loader):
    return module_loader("platform/filter_plugins/secret_delivery.py")


def test_root_requires_every_source_revision_and_sync(delivery):
    root = {
        "spec": {"sources": [{}, {}]},
        "status": {"sync": {"status": "Synced", "revisions": ["new", "new"]}},
    }
    assert delivery.platform_root_ready(root, "new")
    root["status"]["sync"]["revisions"][1] = "old"
    assert not delivery.platform_root_ready(root, "new")
    root["status"]["sync"]["revisions"] = ["new"]
    assert not delivery.platform_root_ready(root, "new")
    root["status"]["sync"]["revisions"] = ["new", "new"]
    root["status"]["sync"]["status"] = "OutOfSync"
    assert not delivery.platform_root_ready(root, "new")


def test_ready_requires_fresh_success_for_this_refresh(delivery):
    now = datetime.now(timezone.utc)
    metadata = {
        "uid": "secret",
        "generation": 1,
        "annotations": {"force-sync": "request"},
    }
    patch = {"metadata": metadata, "status": {"syncedResourceVersion": "previous"}}
    status = {
        "conditions": [{"type": "Ready", "status": "True"}],
        "refreshTime": now.isoformat(),
        "syncedResourceVersion": "current",
    }
    resource = {"metadata": metadata, "status": status}
    assert delivery.platform_secret_ready(resource, patch, now.timestamp())
    for change in (
        {"syncedResourceVersion": "previous"},
        {"refreshTime": "2000-01-01T00:00:00Z"},
        {"refreshTime": "invalid"},
        {"conditions": [{"type": "Ready", "status": "False"}]},
    ):
        assert not delivery.platform_secret_ready(
            resource | {"status": status | change}, patch, now.timestamp()
        )
    for change in (
        {"uid": "replacement"},
        {"generation": 2},
        {"annotations": {"force-sync": "other"}},
    ):
        assert not delivery.platform_secret_ready(
            resource | {"metadata": metadata | change}, patch, now.timestamp()
        )


def test_only_children_owned_by_expected_appset_count(delivery):
    resources = [
        {"metadata": {"name": "child", "ownerReferences": [{"uid": "expected"}]}},
        {"metadata": {"name": "unrelated", "ownerReferences": [{"uid": "other"}]}},
    ]
    assert delivery.platform_owned_applications(resources, "expected") == ["child"]
