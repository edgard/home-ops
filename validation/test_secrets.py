"""The native CLI may only resolve committed references for the chosen command."""

import pytest


@pytest.fixture
def cli(module_loader):
    return module_loader("cli_secrets/files/scoped.py")


def test_provider_receives_only_local_session_and_settings(cli):
    host = {
        "HOME": "/home/operator",
        "KUBECONFIG": "/tmp/config",
        "SSH_AUTH_SOCK": "/tmp/workstation-agent",
        "OP_ACCOUNT": "personal",
        "OP_SESSION_personal": "local-session",
        "OP_SERVICE_ACCOUNT_TOKEN": "bypass",
        "OP_CONNECT_HOST": "alternate-provider",
        "OP_CONNECT_TOKEN": "bypass",
        "OP_RUN_NO_MASKING": "true",
        "UNRELATED": "op://Private/unrelated/password",
        "AWS_ACCESS_KEY_ID": "wrong-scope",
        "TF_VAR_cloudflare_api_token": "wrong-scope",
        "ESO_OP_SERVICE_ACCOUNT_TOKEN": "stale",
        "ANSIBLE_VAULT_PASSWORD_FILE": "/tmp/untrusted",
    }
    env = cli.provider_environment(host)
    assert env["OP_SESSION_personal"] == "local-session"
    assert env["KUBECONFIG"] == "/tmp/config"
    assert (
        not (set(host) - {"HOME", "KUBECONFIG", "OP_ACCOUNT", "OP_SESSION_personal"})
        & env.keys()
    )
    host["KUBECONFIG"] = "op://Private/unrelated/password"
    with pytest.raises(SystemExit, match="secret reference"):
        cli.provider_environment(host)


def test_child_receives_only_requested_material_verbatim(cli):
    value = 'line one\n$(command) `literal` \\"\n'
    host = {
        "TALOS_SECRETS_YAML": value,
        "TALOS_NODE": "node",
        "SSH_AUTH_SOCK": "/tmp/workstation-agent",
        "OP_SESSION_personal": "local-session",
        "OP_SERVICE_ACCOUNT_TOKEN": "bypass",
        "ESO_OP_SERVICE_ACCOUNT_TOKEN": "wrong-scope",
        "AWS_ACCESS_KEY_ID": "wrong-scope",
    }
    assert cli.command_environment(host, cli.PLAYBOOK_SCOPES["cluster-create.yml"]) == {
        "TALOS_NODE": "node",
        "TALOS_SECRETS_YAML": value,
    }
    host["ESO_OP_SERVICE_ACCOUNT_TOKEN"] = ""
    for scope in ("cluster", "terraform"):
        with pytest.raises(SystemExit, match="empty or missing"):
            cli.command_environment(host, scope)
