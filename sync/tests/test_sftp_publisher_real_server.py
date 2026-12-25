"""The adapter against a real sftp server, to check what a stand-in cannot: that the commands do
what they say on OpenSSH.

The server is a throwaway ``sshd`` started by the test: it listens on this machine only, on a free
port, with keys generated for the test in its temporary folder, and it accepts nothing but sftp
into that folder. It reads none of the user's ssh files, and neither does the client. Skipped where
there is no ``sshd`` or where it cannot run without being root.
"""

import getpass
import socket
import subprocess
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

from app.sftp_publisher import SFTP, PushFailedError, SftpPublisher

SSHD = Path("/usr/sbin/sshd")
KEYGEN = Path("/usr/bin/ssh-keygen")
ALIAS = "example-box"


@dataclass
class Server:
    received: Path
    client_config: Path


def new_key(path: Path) -> str:
    """Generate a key pair with no passphrase and return the public half."""
    subprocess.run(
        [str(KEYGEN), "-q", "-t", "ed25519", "-N", "", "-C", "test", "-f", str(path)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return path.with_suffix(".pub").read_text(encoding="utf-8").strip()


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def accepts_connections(port: int, within: float = 5.0) -> bool:
    deadline = time.monotonic() + within
    while time.monotonic() < deadline:
        with socket.socket() as probe:
            probe.settimeout(0.2)
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.05)
    return False


@pytest.fixture
def server(tmp_path: Path) -> Iterator[Server]:
    if not (SSHD.exists() and KEYGEN.exists() and SFTP.exists()):
        pytest.skip("no OpenSSH server on this machine")

    keys = tmp_path / "keys"
    keys.mkdir(mode=0o700)
    host_public = new_key(keys / "host")
    client_public = new_key(keys / "client")
    authorized = keys / "authorized_keys"
    authorized.write_text(f"restrict {client_public}\n", encoding="utf-8")
    authorized.chmod(0o600)

    received = tmp_path / "received"
    received.mkdir()
    port = free_port()

    server_config = tmp_path / "sshd_config"
    server_config.write_text(
        f"Port {port}\n"
        "ListenAddress 127.0.0.1\n"
        f"HostKey {keys / 'host'}\n"
        "PidFile none\n"
        f"AuthorizedKeysFile {authorized}\n"
        "PasswordAuthentication no\n"
        "KbdInteractiveAuthentication no\n"
        "UsePAM no\n"
        "StrictModes no\n"
        "AllowTcpForwarding no\n"
        f"ForceCommand internal-sftp -d {received}\n"
        "Subsystem sftp internal-sftp\n",
        encoding="utf-8",
    )
    known_hosts = tmp_path / "known_hosts"
    key_type, key_body = host_public.split()[:2]
    known_hosts.write_text(f"[127.0.0.1]:{port} {key_type} {key_body}\n", encoding="utf-8")
    client_config = tmp_path / "ssh_config"
    client_config.write_text(
        f"Host {ALIAS}\n"
        "  HostName 127.0.0.1\n"
        f"  Port {port}\n"
        f"  User {getpass.getuser()}\n"
        f"  IdentityFile {keys / 'client'}\n"
        f"  UserKnownHostsFile {known_hosts}\n"
        "  GlobalKnownHostsFile /dev/null\n",
        encoding="utf-8",
    )

    process = subprocess.Popen(
        [str(SSHD), "-D", "-e", "-f", str(server_config)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        if not accepts_connections(port):
            pytest.skip("sshd did not start without being root")
        yield Server(received=received, client_config=client_config)
    finally:
        process.terminate()
        process.wait(timeout=5)


@pytest.fixture
def data_file(tmp_path: Path) -> Path:
    folder = tmp_path / "Application Support" / "cycle-tracker"
    folder.mkdir(parents=True)
    file = folder / "cycle-data.bin"
    file.write_bytes(b"invented ciphertext, first sync")
    file.chmod(0o600)
    return file


def publisher(server: Server) -> SftpPublisher:
    return SftpPublisher(ALIAS, config=server.client_config, timeout=20)


def test_the_file_arrives_whole_readable_by_the_group_and_with_no_temporary_left(
    server: Server, data_file: Path
) -> None:
    publisher(server).publish(data_file)
    arrived = server.received / "cycle-data.bin"
    assert arrived.read_bytes() == data_file.read_bytes()
    assert arrived.stat().st_mode & 0o777 == 0o640
    assert [entry.name for entry in server.received.iterdir()] == ["cycle-data.bin"]


def test_the_next_push_replaces_the_previous_file(server: Server, data_file: Path) -> None:
    publisher(server).publish(data_file)
    data_file.write_bytes(b"invented ciphertext, second sync")
    publisher(server).publish(data_file)
    assert (server.received / "cycle-data.bin").read_bytes() == b"invented ciphertext, second sync"


def test_a_push_the_server_refuses_fails_and_leaves_the_served_file_alone(
    server: Server, data_file: Path
) -> None:
    publisher(server).publish(data_file)
    served = (server.received / "cycle-data.bin").read_bytes()
    data_file.write_bytes(b"invented ciphertext, second sync")
    server.received.chmod(0o500)
    try:
        with pytest.raises(PushFailedError):
            publisher(server).publish(data_file)
    finally:
        server.received.chmod(0o700)
    assert (server.received / "cycle-data.bin").read_bytes() == served


def test_a_server_with_another_host_key_is_refused(
    server: Server, data_file: Path, tmp_path: Path
) -> None:
    other_public = new_key(tmp_path / "other_host")
    key_type, key_body = other_public.split()[:2]
    known_hosts = tmp_path / "known_hosts"
    address = known_hosts.read_text(encoding="utf-8").split()[0]
    known_hosts.write_text(f"{address} {key_type} {key_body}\n", encoding="utf-8")
    with pytest.raises(PushFailedError):
        publisher(server).publish(data_file)
    assert list(server.received.iterdir()) == []
