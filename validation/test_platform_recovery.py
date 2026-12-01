"""Prevent data loss or incomplete application recovery at first handoff."""

import pytest
from ansible.errors import AnsibleFilterError


def test_recovery_requires_immutable_restic_receipt(module_loader):
    storage = module_loader("platform/filter_plugins/storage.py")
    uid = "f75ad2e5-0023-4a7e-8132-49fe8c8e68cf"
    data = {
        "namespace": "selfhosted",
        "name": "paperless",
        "uid": uid,
        "pool_guid": "120",
        "dataset_guid": "121",
        "snapshot": "recovery-fixture",
        "snapshot_guid": "122",
        "restic_snapshot": "a" * 64,
        "verification": "restic-verify",
    }
    receipt = {
        "metadata": {"namespace": "selfhosted", "name": "platform-recovery-" + uid},
        "immutable": True,
        "data": data,
    }
    assert storage.recovery_claims([receipt], "120") == [data]
    for records in (
        [],
        [dict(receipt, immutable=False)],
        [dict(receipt, data=dict(data, verification="unverified"))],
    ):
        with pytest.raises(AnsibleFilterError):
            storage.recovery_claims(records, "120")


def test_direct_pool_writer_must_stop_before_restore(module_loader):
    storage = module_loader("platform/filter_plugins/storage.py")
    mount = {"name": "shared", "mountPath": "/files"}
    pod = {
        "kind": "Pod",
        "metadata": {"name": "writer", "namespace": "another-namespace"},
        "spec": {
            "containers": [{"volumeMounts": [mount]}],
            "volumes": [
                {"name": "shared", "hostPath": {"path": "/var/mnt/dpool/dump"}}
            ],
        },
    }
    inventory = [{"api_found": True, "item": {"kind": "Pod"}, "resources": [pod]}]
    assert storage.recovery_consumers(inventory, []) == ["Pod another-namespace/writer"]
    mount["readOnly"] = True
    assert storage.recovery_consumers(inventory, []) == []
