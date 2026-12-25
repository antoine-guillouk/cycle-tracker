import stat
from pathlib import Path

import pytest

from app.datafile import write_private_atomic


def mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def test_the_file_is_readable_by_its_owner_only(tmp_path: Path) -> None:
    target = tmp_path / "cycle-tracker" / "data.bin"
    write_private_atomic(target, b"sealed")
    assert target.read_bytes() == b"sealed"
    assert mode(target) == 0o600


def test_the_directory_is_created_for_its_owner_only(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b" / "data.bin"
    write_private_atomic(target, b"x")
    assert mode(target.parent) == 0o700


def test_an_existing_directory_is_tightened(tmp_path: Path) -> None:
    folder = tmp_path / "open"
    folder.mkdir(mode=0o755)
    folder.chmod(0o755)
    write_private_atomic(folder / "data.bin", b"x")
    assert mode(folder) == 0o700


def test_an_existing_file_is_replaced(tmp_path: Path) -> None:
    target = tmp_path / "data.bin"
    target.write_bytes(b"old")
    target.chmod(0o644)
    write_private_atomic(target, b"new")
    assert target.read_bytes() == b"new"
    assert mode(target) == 0o600


def test_no_temporary_file_is_left_behind(tmp_path: Path) -> None:
    write_private_atomic(tmp_path / "data.bin", b"x")
    assert [p.name for p in tmp_path.iterdir()] == ["data.bin"]


def test_a_failed_write_leaves_no_temporary_file(tmp_path: Path) -> None:
    target = tmp_path / "data.bin"
    target.mkdir()  # replacing a directory with a file fails
    with pytest.raises(OSError):
        write_private_atomic(target, b"x")
    assert [p.name for p in tmp_path.iterdir()] == ["data.bin"]
    assert target.is_dir()
