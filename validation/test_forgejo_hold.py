"""A runner can reuse restored access without touching protected storage."""

import pytest

from validation.sources import SourceError


def test_claimless_runner_blocks_cold_release(module_loader):
    idle = module_loader("platform/filter_plugins/forgejo.py").forgejo_idle
    pod = {"containers": [{"name": "worker", "image": "example/worker"}]}
    deployment = {
        "kind": "Deployment",
        "metadata": {"namespace": "selfhosted", "name": "worker"},
        "spec": {"template": {"spec": pod}},
    }
    inventory = [{"resources": [deployment]}]
    assert idle(inventory)
    pod["volumes"] = [{"secret": {"secretName": "forgejo-runner-credentials"}}]
    assert not idle(inventory)
    del pod["volumes"]
    pod["containers"][0]["image"] = "data.forgejo.org/forgejo/runner:13"
    assert not idle(inventory)


def test_sibling_can_restore_access_despite_idle_cluster(module_loader):
    hold = module_loader("platform/files/forgejo_hold.py")
    idle = module_loader("platform/filter_plugins/forgejo.py").forgejo_idle
    pod = {"containers": [{"image": "example/worker"}]}
    controller = {
        "apiVersion": "v1",
        "kind": "ReplicationController",
        "metadata": {"name": "worker"},
        "spec": {"replicas": 0, "template": {"spec": pod}},
    }
    assert idle([{"resources": []}])
    hold.check_sibling("worker", [controller], [])
    pod["volumes"] = [{"persistentVolumeClaim": {"claimName": "forgejo"}}]
    with pytest.raises(SourceError):
        hold.check_sibling("worker", [controller], [])
    pod["volumes"] = [
        {"projected": {"sources": [{"secret": {"name": "forgejo-runner-credentials"}}]}}
    ]
    service = {"kind": "Service", "metadata": {"name": "worker"}}
    with pytest.raises(SourceError):
        hold.check_sibling("worker", [service], [controller])
    assert not idle([{"resources": [controller]}])
    del controller["spec"]["template"]
    assert not idle([{"resources": [controller]}])
