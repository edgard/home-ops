import json

import pytest
from jsonschema import Draft4Validator

from validation.kubevirt import vm_schema
from validation.schemas import export
from validation.sources import SourceError, read_yaml


def test_kubevirt_release(repo_root, tmp_path):
    app = repo_root / "apps/kubevirt/kubevirt"
    operator = read_yaml(app / "manifests/kubevirt-operator.yaml", multiple=True)
    cr = read_yaml(app / "values.yaml")["rawResources"]["kubevirt"]["manifest"]
    inputs = [("kubevirt", "kubevirt", doc) for doc in [*operator, cr]]
    target = read_yaml(
        repo_root
        / "apps/platform-system/tuppr/manifests/tuppr-kubernetes.kubernetesupgrade.yaml"
    )["spec"]["kubernetes"]["version"]
    export(tmp_path, [vm_schema(repo_root, target, inputs)])
    schema = json.loads((tmp_path / "kubevirt.io/virtualmachine_v1.json").read_text())
    validator = Draft4Validator(schema)
    domain = {"devices": {}}
    vm = {"spec": {"template": {"spec": {"domain": domain}}}}
    assert validator.is_valid(vm)
    domain["cpu"] = {"cores": "wrong"}
    assert not validator.is_valid(vm)

    with pytest.raises(SourceError, match="schema"):
        vm_schema(tmp_path, target, inputs)
    with pytest.raises(SourceError, match="Kubernetes"):
        vm_schema(repo_root, "v9.99.0", inputs)
    with pytest.raises(SourceError, match="operator release"):
        vm_schema(repo_root, target, inputs[1:])
    cr["spec"]["imageTag"] = "v9.99.0"
    with pytest.raises(SourceError, match="imageTag"):
        vm_schema(repo_root, target, inputs)
