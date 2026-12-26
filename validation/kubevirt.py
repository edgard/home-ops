"""Keep the imported operator and its dynamically installed VM schema together."""

import hashlib
import json

from packaging.specifiers import SpecifierSet

from validation.sources import require

# See docs/wiki/apps/kubevirt/kubevirt.md for the two upstream sources.
RELEASE = "v1.10.0"
KUBERNETES = SpecifierSet(">=1.35,<1.38")
OPERATOR_SHA256 = "30c080ccf8aef9f00a80f7b10cb0c0a807b09ff2789700833b080187f7c12b6d"
VM_SCHEMA_SHA256 = "947ae1fba2aeb4911c24591fa9c60d3aa72f4d6e9c086c4317d0c2d9ee5f56f5"


def vm_schema(root, version, inputs):
    """Use the gate's parsed manifests and Helm render, including future VM apps."""
    require(
        version in KUBERNETES,
        f"KubeVirt {RELEASE}: Kubernetes {version} outside {KUBERNETES}",
    )
    operator, tags = [], []
    for namespace, app, doc in inputs:
        kind = doc["kind"]
        if (namespace, app) == ("kubevirt", "kubevirt"):
            if kind == "KubeVirt":
                tags.append(doc["spec"].get("imageTag"))
            else:
                operator.append(doc)
        if kind == "VirtualMachine":
            require(
                doc["apiVersion"] == "kubevirt.io/v1", "Unsupported VirtualMachine API"
            )
        if kind == "CustomResourceDefinition":
            require(
                doc["metadata"]["name"] != "virtualmachines.kubevirt.io",
                "Only virt-operator may install virtualmachines.kubevirt.io",
            )
    require(tags == [RELEASE], f"KubeVirt: expected one CR with imageTag {RELEASE}")
    # Hash parsed objects so reformatting the upstream YAML is harmless.
    require(
        hashlib.sha256(json.dumps(operator, sort_keys=True).encode()).hexdigest()
        == OPERATOR_SHA256,
        f"KubeVirt {RELEASE}: incomplete or modified operator release",
    )
    path = root / "validation" / f"kubevirt-virtualmachine-{RELEASE}.json"
    require(
        path.is_file()
        and hashlib.sha256(path.read_bytes()).hexdigest() == VM_SCHEMA_SHA256,
        f"KubeVirt {RELEASE}: missing or modified VirtualMachine schema",
    )
    return path
