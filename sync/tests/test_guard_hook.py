import importlib.util
import io
import json
from pathlib import Path
from types import ModuleType

import pytest

HOOK = Path(__file__).resolve().parents[2] / ".claude" / "hooks" / "guard_health_data.py"


def load_hook() -> ModuleType:
    spec = importlib.util.spec_from_file_location("guard_health_data", HOOK)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verdict(monkeypatch: pytest.MonkeyPatch, **tool_input: str) -> int:
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"tool_input": tool_input})))
    return int(load_hook().main())


@pytest.mark.parametrize("sub_command", ["show-key", "import-tokens"])
def test_commands_that_reveal_or_move_secrets_are_blocked(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], sub_command: str
) -> None:
    command = f"cd sync && uv run python -m scripts.cycle_sync {sub_command}"
    assert verdict(monkeypatch, command=command) == 2
    assert "account owner" in capsys.readouterr().err


@pytest.mark.parametrize("sub_command", ["run", "init-key"])
def test_the_other_sync_commands_are_not_blocked(
    monkeypatch: pytest.MonkeyPatch, sub_command: str
) -> None:
    assert verdict(monkeypatch, command=f"uv run python -m scripts.cycle_sync {sub_command}") == 0


def test_reading_the_private_folder_is_still_blocked(monkeypatch: pytest.MonkeyPatch) -> None:
    assert verdict(monkeypatch, file_path="/repo/sync/.local/garmin_dump.json") == 2


def test_the_schema_file_stays_readable(monkeypatch: pytest.MonkeyPatch) -> None:
    assert verdict(monkeypatch, file_path="/repo/sync/.local/garmin_schema.json") == 0


@pytest.mark.parametrize(
    "tool_input",
    [
        {"file_path": "/Users/someone/.ssh/id_ed25519"},
        {"file_path": "/Users/someone/.ssh/config"},
        {"command": "cat ~/.ssh/known_hosts"},
        {"path": "/Users/someone/.ssh"},
    ],
)
def test_the_ssh_folder_is_blocked(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tool_input: dict[str, str]
) -> None:
    assert verdict(monkeypatch, **tool_input) == 2
    assert "SSH keys" in capsys.readouterr().err


@pytest.mark.parametrize(
    "command",
    [
        "ssh admin@example-box",
        "sftp example-box",
        "scp deploy/Caddyfile admin@example-box:/tmp/",
        "rsync -rt --delete web/dist/ admin@example-box:/srv/app/",
        "/usr/bin/sftp -b - example-box",
        "cd web && npm run build && rsync -rt dist/ example-box:/srv/app/",
        "true; ssh example-box",
        "echo example-box | xargs ssh",
        "sudo scp file example-box:/tmp/",
        "env LC_ALL=C ssh example-box",
        "LC_ALL=C sftp example-box",
        "bash -c 'ssh example-box'",
        "result=$(ssh example-box uptime)",
        "CYCLE_PUSH_TARGET=example-box uv run python -m scripts.cycle_sync run",
        "export CYCLE_PUSH_TARGET=example-box",
        "uv run python -m scripts.install_launchd --push-target example-box",
    ],
)
def test_reaching_the_pi_or_making_the_sync_push_is_blocked(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    assert verdict(monkeypatch, command=command) == 2
    assert "the owner's" in capsys.readouterr().err


@pytest.mark.parametrize(
    "command",
    [
        "uv run pytest tests/test_sftp_publisher.py",
        "uv run python -m scripts.cycle_sync run",
        "uv run python -m scripts.install_launchd",
        "git grep -n sftp",
        "git commit -m 'Push the file over sftp, then rename it'",
        "ls -l /usr/bin/sftp /usr/sbin/sshd",
        "which rsync",
        "ssh-keygen -lf /tmp/host_key.pub",
    ],
)
def test_naming_the_remote_commands_without_running_them_is_not_blocked(
    monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    assert verdict(monkeypatch, command=command) == 0


def test_code_and_tests_about_the_push_are_not_blocked(monkeypatch: pytest.MonkeyPatch) -> None:
    assert verdict(monkeypatch, file_path="/repo/sync/app/sftp_publisher.py") == 0
    assert verdict(monkeypatch, command="uv run pytest tests/test_sftp_publisher.py") == 0


def test_ordinary_commands_are_not_blocked(monkeypatch: pytest.MonkeyPatch) -> None:
    assert verdict(monkeypatch, command="uv run pytest") == 0
