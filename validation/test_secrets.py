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
    assert cli.command_environment(host, cli.COMMAND_SCOPES["cluster-create.yml"]) == {
        "TALOS_NODE": "node",
        "TALOS_SECRETS_YAML": value,
    }
    host["ESO_OP_SERVICE_ACCOUNT_TOKEN"] = ""
    for scope in ("cluster", "terraform"):
        with pytest.raises(SystemExit, match="empty or missing"):
            cli.command_environment(host, scope)


def test_github_token_is_scoped_to_tofu_plan_and_apply(cli, monkeypatch):
    from types import SimpleNamespace

    calls = {}

    def run(argv, *, env, **kwargs):
        if argv[0] == "gh":
            assert "AWS_SECRET_ACCESS_KEY" not in env
            assert "TF_VAR_cloudflare_api_token" not in env
            assert kwargs["capture_output"]
            return SimpleNamespace(stdout="synthetic-token\n")
        calls[argv[1]] = env.get("TF_VAR_github_token")
        return SimpleNamespace(returncode=2 if argv[1] == "plan" else 0)

    monkeypatch.setattr(cli.subprocess, "run", run)
    cli.run_tofu(
        {"AWS_SECRET_ACCESS_KEY": "backend", "TF_VAR_cloudflare_api_token": "dns"},
        apply=True,
    )
    assert calls == dict(
        init=None, validate=None, plan="synthetic-token", apply="synthetic-token"
    )


def test_provider_requires_every_scoped_field(module_loader, monkeypatch):
    from types import SimpleNamespace

    access = module_loader("platform/files/application_access.py")
    monkeypatch.setenv("ESO_OP_SERVICE_ACCOUNT_TOKEN", "fake")

    def run(argv, **kwargs):
        assert "OP_SESSION" not in kwargs["env"]
        if argv[1] == "vault":
            return SimpleNamespace(stdout=b'[{"name":"only"}]')
        assert argv[1] == "read"
        return SimpleNamespace(stdout=b"" if argv[-1].endswith("/empty") else b"fake")

    monkeypatch.setattr(access.subprocess, "run", run)
    fields = {"argocd_repo_username/value", "argocd_repo_password/value"}
    assert len(access.read_application("only", fields)) == 2
    with pytest.raises(ValueError, match="Empty application credential"):
        access.read_application("only", fields | {"workload/empty"})
    with pytest.raises(ValueError, match="Unexpected vault"):
        access.read_application("other", fields)
