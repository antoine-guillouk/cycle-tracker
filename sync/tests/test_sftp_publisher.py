import shlex
import subprocess
from pathlib import Path

import pytest

from app.sftp_publisher import PushFailedError, SftpPublisher, is_host_alias

# An invented alias: the real one lives in the user's ssh configuration, never in the repo.
TARGET = "example-box"


class StubSftp:
    """A program that stands in for ``sftp``: it records how it was started and what it was fed."""

    def __init__(self, folder: Path, ending: str = "exit 0") -> None:
        self.folder = folder
        self.program = folder / "sftp"
        record = shlex.quote(str(folder))
        self.program.write_text(
            "#!/bin/sh\n"
            f'printf "%s\\n" "$@" > {record}/arguments\n'
            f"pwd > {record}/started-in\n"
            f"cat > {record}/commands\n"
            "echo something-on-stdout\n"
            "echo something-on-stderr >&2\n"
            f"{ending}\n",
            encoding="utf-8",
        )
        self.program.chmod(0o700)

    @property
    def started(self) -> bool:
        return (self.folder / "arguments").exists()

    def arguments(self) -> list[str]:
        return (self.folder / "arguments").read_text(encoding="utf-8").splitlines()

    def commands(self) -> list[str]:
        return (self.folder / "commands").read_text(encoding="utf-8").splitlines()

    def started_in(self) -> Path:
        return Path((self.folder / "started-in").read_text(encoding="utf-8").strip())


@pytest.fixture
def stub(tmp_path: Path) -> StubSftp:
    folder = tmp_path / "stub"
    folder.mkdir()
    return StubSftp(folder)


@pytest.fixture
def data_file(tmp_path: Path) -> Path:
    # A space in the folder's name, as in "Application Support".
    folder = tmp_path / "Application Support" / "cycle-tracker"
    folder.mkdir(parents=True)
    file = folder / "cycle-data.bin"
    file.write_bytes(b"invented ciphertext")
    return file


def test_the_file_is_uploaded_under_a_temporary_name_then_renamed(
    stub: StubSftp, data_file: Path
) -> None:
    SftpPublisher(TARGET, sftp=stub.program).publish(data_file)
    assert stub.commands() == [
        "put cycle-data.bin .cycle-data.bin.tmp",
        "chmod 640 .cycle-data.bin.tmp",
        "rename .cycle-data.bin.tmp cycle-data.bin",
    ]


def test_sftp_runs_from_the_files_folder_so_no_path_is_quoted(
    stub: StubSftp, data_file: Path
) -> None:
    SftpPublisher(TARGET, sftp=stub.program).publish(data_file)
    assert stub.started_in().resolve() == data_file.parent.resolve()
    assert " " in str(data_file.parent)
    assert all(" " not in name for line in stub.commands() for name in line.split(" ")[1:])


def test_sftp_reads_its_commands_from_standard_input_and_connects_to_the_alias(
    stub: StubSftp, data_file: Path
) -> None:
    SftpPublisher(TARGET, sftp=stub.program).publish(data_file)
    arguments = stub.arguments()
    assert arguments[:2] == ["-b", "-"]
    assert arguments[-1] == TARGET


def test_sftp_never_asks_and_trusts_only_the_recorded_host_key_and_the_named_key(
    stub: StubSftp, data_file: Path
) -> None:
    SftpPublisher(TARGET, sftp=stub.program).publish(data_file)
    options = [value for flag, value in zip(stub.arguments(), stub.arguments()[1:]) if flag == "-o"]
    assert "BatchMode=yes" in options
    assert "StrictHostKeyChecking=yes" in options
    assert "IdentitiesOnly=yes" in options
    assert any(option.startswith("ConnectTimeout=") for option in options)


def test_the_users_ssh_configuration_is_used_unless_another_is_given(
    stub: StubSftp, data_file: Path, tmp_path: Path
) -> None:
    SftpPublisher(TARGET, sftp=stub.program).publish(data_file)
    assert "-F" not in stub.arguments()
    other = tmp_path / "ssh_config"
    SftpPublisher(TARGET, sftp=stub.program, config=other).publish(data_file)
    assert stub.arguments()[2:4] == ["-F", str(other)]


def test_an_error_from_sftp_is_a_failed_push(tmp_path: Path, data_file: Path) -> None:
    folder = tmp_path / "failing"
    folder.mkdir()
    failing = StubSftp(folder, ending="exit 1")
    with pytest.raises(PushFailedError):
        SftpPublisher(TARGET, sftp=failing.program).publish(data_file)


def test_a_push_that_hangs_is_given_up(tmp_path: Path, data_file: Path) -> None:
    folder = tmp_path / "hanging"
    folder.mkdir()
    hanging = StubSftp(folder, ending="exec sleep 30")
    with pytest.raises(subprocess.TimeoutExpired):
        SftpPublisher(TARGET, sftp=hanging.program, timeout=0.3).publish(data_file)


def test_nothing_sftp_says_reaches_the_log(
    stub: StubSftp, data_file: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    SftpPublisher(TARGET, sftp=stub.program).publish(data_file)
    captured = capfd.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_a_failed_push_carries_no_message(tmp_path: Path, data_file: Path) -> None:
    folder = tmp_path / "failing"
    folder.mkdir()
    failing = StubSftp(folder, ending="exit 255")
    with pytest.raises(PushFailedError) as caught:
        SftpPublisher(TARGET, sftp=failing.program).publish(data_file)
    assert str(caught.value) == ""


@pytest.mark.parametrize(
    "target",
    ["", "-oProxyCommand=anything", "someone@example-box", "example box", "example-box:folder"],
)
def test_a_target_that_is_not_a_plain_alias_is_refused_before_sftp_starts(
    stub: StubSftp, data_file: Path, target: str
) -> None:
    assert not is_host_alias(target)
    with pytest.raises(ValueError, match="host alias"):
        SftpPublisher(target, sftp=stub.program).publish(data_file)
    assert not stub.started


def test_a_file_name_that_is_not_plain_is_refused_before_sftp_starts(
    stub: StubSftp, tmp_path: Path
) -> None:
    odd = tmp_path / "two words.bin"
    odd.write_bytes(b"invented ciphertext")
    with pytest.raises(ValueError, match="plain name"):
        SftpPublisher(TARGET, sftp=stub.program).publish(odd)
    assert not stub.started


def test_an_ordinary_alias_is_accepted() -> None:
    assert is_host_alias("example-box")
    assert is_host_alias("box.home_1")
