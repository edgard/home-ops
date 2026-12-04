"""Direct checks for credential exposure and infrastructure compatibility."""

import re
import subprocess
import tomllib
from pathlib import Path

import hcl2
from hcl2.utils import SerializationOptions
from packaging.specifiers import SpecifierSet
from packaging.version import Version as SemanticVersion

from validation.sources import read_json5, read_yaml


def read_toml(path):
    return tomllib.loads(Path(path).read_text())


def terraform_sources(root):
    root = Path(root)
    tracked = subprocess.run(
        ["git", "ls-files", "-z", "--", "terraform"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    paths = [root / path for path in tracked.stdout.split("\0") if path.endswith(".tf")]
    assert paths, "tracked Terraform sources"
    options = SerializationOptions(
        strip_string_quotes=True, with_comments=False, explicit_blocks=False
    )
    result = {}
    for path in paths:
        with path.open() as source:
            result[path.relative_to(root)] = hcl2.load(
                source, serialization_options=options
            )
    return result


def assert_terraform(root):
    documents = terraform_sources(root)
    pins = [
        provider["version"]
        for document in documents.values()
        for block in document.get("terraform", [])
        for required in block.get("required_providers", [])
        for provider in required.values()
        if provider.get("source") == "cloudflare/cloudflare" and "version" in provider
    ]
    rules = read_json5(Path(root) / ".renovaterc.json5")["packageRules"]
    limits = [
        rule["allowedVersions"][1:]
        for rule in rules
        if "terraform-provider" in rule.get("matchDatasources", [])
        and "cloudflare/cloudflare" in rule.get("matchPackageNames", [])
        and rule.get("allowedVersions", "").startswith("<")
    ]
    assert len(pins) == len(limits) == 1, "unambiguous Cloudflare compatibility pin"
    assert SemanticVersion(pins[0]) < SemanticVersion(limits[0]), (
        "Cloudflare compatibility limit"
    )


def test_secret_scopes_and_shared_vault(repo_root, module_loader):
    cli = module_loader("cli_secrets/files/scoped.py")
    store = read_yaml(
        repo_root
        / "apps/platform-system/external-secrets/manifests/onepassword-store.clustersecretstore.yaml"
    )
    vault = store["spec"]["provider"]["onepasswordSDK"]["vault"]
    assert vault == "Homelab"
    tailscale = read_yaml(
        repo_root
        / "apps/platform-system/tailscale-router/manifests/tailscale-router-credentials.externalsecret.yaml"
    )
    shared = next(
        row["remoteRef"]
        for row in tailscale["spec"]["data"]
        if row["secretKey"] == "client_secret"
    )
    terraform = {
        "AWS_ACCESS_KEY_ID": f"op://{vault}/terraform_backend_access_key_id/value",
        "AWS_SECRET_ACCESS_KEY": f"op://{vault}/terraform_backend_secret_access_key/value",
        "TF_VAR_cloudflare_api_token": f"op://{vault}/cloudflare_token/value",
        "TF_VAR_cloudflare_zone_id": f"op://{vault}/cloudflare_zone_id/value",
        "TF_VAR_tailscale_client_id": f"op://{vault}/tailscale_oauth_client_id/value",
        "TF_VAR_tailscale_client_secret": f"op://{vault}/{shared['key']}",
    }
    talos = {"TALOS_SECRETS_YAML": f"op://{vault}/talos_secrets_yaml/value"}
    platform = {"ESO_OP_SERVICE_ACCOUNT_TOKEN": "op://Personal/_home-ops-eso/token"}
    scopes = {
        "talos": talos,
        "platform": platform,
        "cluster": talos | platform,
        "terraform": terraform,
    }
    assert cli.SCOPE_FILES.keys() == scopes.keys()
    for scope, expected in scopes.items():
        entries = [
            line
            for path in cli.SCOPE_FILES[scope]
            for line in path.read_text().splitlines()
        ]
        # Every entry is an approved reference. Reject literals and duplicate overrides.
        matches = (
            len(entries) == len(expected)
            and dict(line.split("=", 1) for line in entries) == expected
        )
        assert matches, f"Unexpected secret declaration for {scope}"


def test_private_artifacts_stay_ignored_and_untracked(repo_root):
    artifacts = [
        ".envrc.backup",
        ".vault-password.backup",
        ".secrets-migration/export.json",
        "terraform/.bw-provider-state",
        "ansible/roles/talos/files/secrets.yaml",
        "ansible/roles/talos/files/secrets.yaml.backup",
        "terraform/crash.123.log",
        "terraform/terraform.tfstate.backup",
        "terraform/recovery.tfplan.backup",
    ]
    ignored = subprocess.run(
        ["git", "check-ignore", "--", *artifacts],
        cwd=repo_root,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    assert set(ignored.stdout.splitlines()) == set(artifacts)
    patterns = [
        ".envrc*",
        ".vault-password*",
        ".secrets-migration/",
        ":(glob)terraform/**/.bw-provider-state",
        ":(glob)terraform/**/.bw-provider-state/**",
        "ansible/roles/talos/files/secrets.*",
        "terraform/**/terraform.tfstate*",
        "terraform/**/*.tfplan*",
        "terraform/**/crash*.log",
    ]
    tracked = subprocess.run(
        ["git", "ls-files", "--", *patterns],
        cwd=repo_root,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    assert not tracked.stdout, "sensitive artifacts must not be tracked"


def test_talos_install_and_upgrade_images_match(repo_root):
    upgrade = read_yaml(
        repo_root / "apps/platform-system/tuppr/manifests/tuppr-talos.talosupgrade.yaml"
    )
    patches = read_yaml(
        repo_root / "ansible/roles/talos/files/controlplane-patch.yaml", multiple=True
    )
    (install,) = (
        doc for doc in patches if doc.get("kind") == "UnattendedInstallConfig"
    )
    assert (
        install["installer"]["image"].rsplit(":", 1)[1]
        == (upgrade["spec"]["talos"]["version"])
    )


def test_cached_talos_config_requires_all_current_kubernetes_images(module_loader):
    matches = module_loader(
        "talos/filter_plugins/generation.py"
    ).talos_kubernetes_images_match
    components = [
        {"kind": kind, "image": "example/component:v1.37.2"}
        for kind in (
            "KubeletConfig",
            "KubeAPIServerConfig",
            "KubeControllerManagerConfig",
            "KubeSchedulerConfig",
            "KubeProxyConfig",
        )
    ]
    assert matches(components, "v1.37.2")
    for index, component in enumerate(components):
        stale = components.copy()
        stale[index] = {**component, "image": "example/component:v1.37.1"}
        assert not matches(stale, "v1.37.2")
    assert not matches([*components[:-1], components[0]], "v1.37.2")


def test_python_interpreter_alignment(repo_root):
    toolchain = read_yaml(repo_root / ".github/actions/setup-toolchain/action.yml")
    python = next(
        step
        for step in toolchain["runs"]["steps"]
        if step.get("uses", "").startswith("actions/setup-python@")
    )
    assert python["with"]["python-version-file"] == "pyproject.toml"
    supported = SpecifierSet(
        read_toml(repo_root / "pyproject.toml")["project"]["requires-python"]
    )
    preferred = re.search(
        r"python([0-9]+\.[0-9]+)",
        read_yaml(repo_root / "Taskfile.yaml")["vars"]["PYTHON_BIN"],
    ).group(1)
    assert preferred in supported, (
        "Task interpreter must satisfy the supported Python range"
    )


def test_cloudflare_provider_stays_below_renovate_limit(repo_root):
    assert_terraform(repo_root)


def test_kubelet_approver_cannot_issue_other_credentials(repo_root):
    source = repo_root / "apps/kube-system/kubelet-csr-approver/values.yaml"
    assert source.is_file(), "automatic approval needs an explicit credential scope"
    values = read_yaml(source)
    rules = values["rbac"]["roles"]["main"]["rules"]
    mutations = {
        (tuple(rule["apiGroups"]), resource, verb, tuple(rule.get("resourceNames", [])))
        for rule in rules
        for resource in rule["resources"]
        for verb in rule["verbs"]
        if verb not in {"get", "list", "watch"}
    }
    assert mutations == {
        (("certificates.k8s.io",), "certificatesigningrequests/approval", "update", ()),
        (
            ("certificates.k8s.io",),
            "signers",
            "approve",
            ("kubernetes.io/kubelet-serving",),
        ),
    }, "automatic approval must never issue API client credentials"
