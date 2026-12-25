"""Pushing the encrypted file to the machine that serves the app (ADR 0010).

The only module that starts ``sftp``. The destination is a host alias from the user's ssh
configuration, which names the host, the account, the key and the expected host key: none of that
is in this repo. The account on the other side can only write one directory.

The copy is uploaded under a temporary name, made readable by the web server, then renamed over the
previous one, so the server never serves a half-written file. ``sftp`` stops at the first command
that fails, so a failed upload never replaces the file being served.

Nothing is printed and no message is kept: an error says only that the push failed.
"""

import re
import subprocess
from pathlib import Path

# The environment variable that names the destination. Unset or empty: the sync does not push.
TARGET_ENV = "CYCLE_PUSH_TARGET"

# Apple's own sftp, not whichever comes first on PATH: it is the one that can take a key's
# passphrase from the Keychain.
SFTP = Path("/usr/bin/sftp")

REMOTE_NAME = "cycle-data.bin"
TEMPORARY_NAME = f".{REMOTE_NAME}.tmp"
# The local file is readable by its owner only, and an upload keeps the mode. The web server reads
# the copy through its group.
REMOTE_MODE = "640"

CONNECT_TIMEOUT_SECONDS = 15
TIMEOUT_SECONDS = 60

_HOST_ALIAS = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
_PLAIN_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


class PushFailedError(Exception):
    """``sftp`` ended with an error: no connection, a refused key, or a refused command."""


def is_host_alias(text: str) -> bool:
    """True for a plain host alias. Rejects anything ``sftp`` could read as an option or an address."""
    return _HOST_ALIAS.fullmatch(text) is not None


class SftpPublisher:
    def __init__(
        self,
        target: str,
        sftp: Path = SFTP,
        timeout: float = TIMEOUT_SECONDS,
        config: Path | None = None,
    ) -> None:
        """``config`` replaces the user's ssh configuration; the tests use it, the sync does not."""
        self._target = target
        self._sftp = sftp
        self._timeout = timeout
        self._config = config

    def publish(self, path: Path) -> None:
        if not is_host_alias(self._target):
            raise ValueError("the push target is not a host alias")
        if not _PLAIN_NAME.fullmatch(path.name):
            raise ValueError("the file name is not a plain name")

        # The file is named without its folder, and sftp runs from that folder: the folder's path
        # (which has a space in it) never has to be quoted in a command.
        commands = (
            f"put {path.name} {TEMPORARY_NAME}\n"
            f"chmod {REMOTE_MODE} {TEMPORARY_NAME}\n"
            f"rename {TEMPORARY_NAME} {REMOTE_NAME}\n"
        )
        arguments = [str(self._sftp), "-b", "-"]
        if self._config is not None:
            arguments += ["-F", str(self._config)]
        arguments += [
            # Never ask anything: the job runs with nobody there to answer.
            "-o",
            "BatchMode=yes",
            "-o",
            f"ConnectTimeout={CONNECT_TIMEOUT_SECONDS}",
            # Only the host key already recorded, and only the key the configuration names.
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "IdentitiesOnly=yes",
            self._target,
        ]
        # A fixed program, arguments checked above, and no shell.
        result = subprocess.run(
            arguments,
            input=commands.encode("ascii"),
            cwd=path.parent,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=self._timeout,
            check=False,
        )
        if result.returncode != 0:
            raise PushFailedError
