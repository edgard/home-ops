"""Direct checks for credential exposure and infrastructure compatibility."""

import subprocess
import tomllib
from urllib.parse import urlsplit
from uuid import UUID

from validation.sources import read_yaml


def assert_secrets(config, tailscale_item, project_id):
    providers = config["providers"]
    assert set(providers) == {"bitwarden"}, "one Bitwarden provider"
    provider = providers["bitwarden"]
    uri = urlsplit(provider["uri"])
    project = UUID(uri.netloc)
    assert uri.scheme == "bws" and not uri.path and project.int, "Bitwarden project URI"
    assert project == UUID(project_id), "shared Bitwarden project for CLI and ESO"
    assert provider["credentials"] == {"access_token": "keyring"}, "Keychain credential"
    assert "cache" not in provider, "no credential cache"
    declarations = config["profiles"]["default"]
    assert declarations, "required secret declarations"
    for name, declaration in declarations.items():
        assert declaration["required"] is True, f"required secret: {name}"
        assert declaration["providers"] == ["bitwarden"], f"one provider: {name}"
        assert (
            isinstance(declaration["ref"]["item"], str) and declaration["ref"]["item"]
        ), f"item reference: {name}"
        assert "as_path" not in declaration, f"environment delivery: {name}"
    for scope, expected in {
        "talos": {"TALOS_SECRETS_YAML"},
        "cluster": {"TALOS_SECRETS_YAML", "ESO_BWS_ACCESS_TOKEN"},
        "platform": {"ESO_BWS_ACCESS_TOKEN"},
        "terraform": {
            name for name in declarations if name.startswith(("AWS_", "TF_VAR_"))
        },
    }.items():
        actual = config["scopes"][scope]["secrets"]
        assert set(actual) == expected and len(actual) == len(expected), (
            f"scope inputs: {scope}"
        )
        assert expected <= declarations.keys(), f"declared scope inputs: {scope}"
    assert (
        declarations["TF_VAR_tailscale_client_id"]["ref"]["item"]
        == "tailscale_oauth_client_id"
    )
    shared = declarations["TF_VAR_tailscale_client_secret"]
    assert shared["ref"]["item"] == tailscale_item, "shared Tailscale application item"


def test_secret_scope_and_project_alignment(repo_root):
    store = read_yaml(
        repo_root
        / "apps/platform-system/external-secrets/manifests/external-secrets-store.clustersecretstore.yaml"
    )
    tailscale = read_yaml(
        repo_root
        / "apps/platform-system/tailscale-router/manifests/tailscale-router-credentials.externalsecret.yaml"
    )
    item = next(
        row["remoteRef"]["key"]
        for row in tailscale["spec"]["data"]
        if row["secretKey"] == "client_secret"
    )
    assert_secrets(
        tomllib.loads((repo_root / "secretspec.toml").read_text()),
        item,
        store["spec"]["provider"]["bitwardensecretsmanager"]["projectID"],
    )


def test_private_artifacts_stay_ignored_and_untracked(repo_root):
    artifacts = [
        ".envrc.backup",
        ".vault-password.backup",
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
