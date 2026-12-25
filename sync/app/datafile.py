"""Writing the encrypted data file to disk.

The file is ciphertext, but it still sits next to a person's health data: it is written readable by
its owner only, in a directory only its owner can enter, and replaced atomically so the web app
never reads a half-written file.
"""

import contextlib
import os
import secrets
from pathlib import Path

DEFAULT_PATH = Path.home() / "Library" / "Application Support" / "cycle-tracker" / "cycle-data.bin"


def write_private_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # mkdir's mode is subject to umask and ignored if the directory already exists.
    path.parent.chmod(0o700)
    # An unpredictable name opened with O_EXCL and O_NOFOLLOW: a pre-planted file or symlink
    # cannot redirect the write or expose the content.
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    try:
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as file:
            file.write(data)
        temporary.replace(path)
    except BaseException:
        with contextlib.suppress(OSError):
            temporary.unlink()
        raise
