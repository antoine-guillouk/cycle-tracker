import plistlib
from pathlib import Path
from typing import Any

import pytest

from app.sftp_publisher import TARGET_ENV
from scripts import install_launchd
from scripts.install_launchd import LABEL, TEMPLATE, render


def rendered(
    sync_dir: str = "/Users/someone/cycle-tracker/sync", push_target: str = ""
) -> dict[str, Any]:
    text = render(
        TEMPLATE.read_text(encoding="utf-8"),
        Path("/opt/homebrew/bin/uv"),
        Path(sync_dir),
        Path("/Users/someone/Library/Logs/cycle-tracker"),
        push_target,
    )
    return plistlib.loads(text.encode("utf-8"))


def test_the_rendered_job_is_a_valid_plist_for_the_sync_command() -> None:
    plist = rendered()
    assert plist["Label"] == LABEL
    assert plist["ProgramArguments"] == [
        "/opt/homebrew/bin/uv",
        "run",
        "python",
        "-m",
        "scripts.cycle_sync",
        "run",
    ]
    assert plist["WorkingDirectory"] == "/Users/someone/cycle-tracker/sync"


def test_no_placeholder_is_left_unfilled() -> None:
    text = render(TEMPLATE.read_text(encoding="utf-8"), Path("/uv"), Path("/sync"), Path("/logs"))
    assert "{{" not in text


def test_the_job_runs_daily_and_at_login_without_restarting_itself() -> None:
    plist = rendered()
    assert plist["StartCalendarInterval"] == {"Hour": 8, "Minute": 0}
    assert plist["RunAtLoad"] is True
    assert "KeepAlive" not in plist


def test_paths_with_xml_characters_stay_valid() -> None:
    plist = rendered("/Users/a&b/<sync>")
    assert plist["WorkingDirectory"] == "/Users/a&b/<sync>"


def test_without_a_push_target_the_job_does_not_push() -> None:
    # The sync treats an empty value as no target.
    assert rendered()["EnvironmentVariables"][TARGET_ENV] == ""


def test_a_push_target_reaches_the_job_through_its_environment() -> None:
    plist = rendered(push_target="example-box")
    assert plist["EnvironmentVariables"][TARGET_ENV] == "example-box"
    assert plist["EnvironmentVariables"]["PATH"].startswith("/opt/homebrew/bin")


def test_a_push_target_that_is_not_a_host_alias_is_refused_and_nothing_is_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plist = tmp_path / "job.plist"
    monkeypatch.setattr(install_launchd, "PLIST", plist)
    monkeypatch.setattr(install_launchd, "LOG_DIR", tmp_path / "logs")
    assert install_launchd.main(["--push-target", "someone@example-box"]) == 1
    assert not plist.exists()
    assert "installed: False" in capsys.readouterr().out


def test_output_and_errors_go_to_the_same_log() -> None:
    plist = rendered()
    assert plist["StandardOutPath"] == plist["StandardErrorPath"]
    assert str(plist["StandardOutPath"]).endswith("/sync.log")
