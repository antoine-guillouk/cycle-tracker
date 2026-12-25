"""Commands for the daily sync. Run from ``sync/``:

    uv run python -m scripts.cycle_sync import-tokens   # once: spike tokens -> Keychain
    uv run python -m scripts.cycle_sync init-key        # once: create the data key in the Keychain
    uv run python -m scripts.cycle_sync run             # the daily job (launchd runs this)
    uv run python -m scripts.cycle_sync show-key        # print the key once, to paste in the browser

Output is booleans and exception type names only, because launchd keeps it in a log file. The one
deliberate exception is ``show-key``, which refuses to print anywhere but a terminal.

Exit codes of ``run``: 0 synced, 1 other failure (network, Garmin down), 2 setup missing (no key or
no tokens), 3 Garmin refused the session (needs a new login, then ``import-tokens``), 4 rate limited.
The job never logs in and never retries: repeated attempts make Garmin's block (429) worse.

When ``CYCLE_PUSH_TARGET`` names a host alias of the ssh configuration, ``run`` pushes a copy of the
encrypted file there after a successful sync (``app/sftp_publisher.py``). It then prints a second
line, ``pushed: True`` or ``pushed: False (ErrorType)``. A failed push does not change the exit
code: the file is written, and the next successful sync pushes again.
"""

import argparse
import json
import os
import sys
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import TextIO

from app.datafile import DEFAULT_PATH
from app.envelope import encode_key, generate_key
from app.garmin_client import (
    GarminAuthError,
    GarminRateLimitError,
    GarminReader,
    read_saved_tokens,
)
from app.job import CycleSource, Outcome, Publisher, run_sync
from app.secret_store import DATA_KEY, GARMIN_TOKENS, KeychainStore, SecretStore
from app.sftp_publisher import TARGET_ENV, SftpPublisher
from scripts.garmin_spike import TOKEN_DIR

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_SETUP = 2
EXIT_SESSION = 3
EXIT_RATE_LIMITED = 4


def looks_like_tokens(text: str) -> bool:
    """True if ``text`` is token JSON that can renew a session. Never reveals the content."""
    try:
        data = json.loads(text)
    except ValueError:
        return False
    return isinstance(data, dict) and all(
        isinstance(data.get(field), str) and data[field]
        for field in ("di_token", "di_refresh_token")
    )


def init_key(store: SecretStore) -> int:
    if store.get(DATA_KEY) is not None:
        print("created: False")
        return EXIT_OK
    store.set(DATA_KEY, encode_key(generate_key()))
    print("created: True")
    return EXIT_OK


def show_key(store: SecretStore, out: TextIO, confirm: Callable[[], str]) -> int:
    if not out.isatty():
        print("refused: the key is only shown on a terminal", file=sys.stderr)
        return EXIT_ERROR
    key = store.get(DATA_KEY)
    if key is None:
        print("no key yet: run init-key first", file=sys.stderr)
        return EXIT_SETUP
    if confirm() != "SHOW":
        print("cancelled", file=sys.stderr)
        return EXIT_ERROR
    print(key, file=out)
    return EXIT_OK


def import_tokens(store: SecretStore, token_dir: Path) -> int:
    try:
        tokens = read_saved_tokens(str(token_dir))
    except (OSError, ValueError) as err:
        print(f"imported: False ({type(err).__name__})")
        return EXIT_SETUP
    if not looks_like_tokens(tokens):
        print("imported: False (not usable tokens)")
        return EXIT_SETUP
    store.set(GARMIN_TOKENS, tokens)
    print("imported: True")
    print("now delete the old token folder: the Keychain holds the tokens from here on")
    return EXIT_OK


def push(publisher: Publisher, path: Path) -> None:
    """Send a copy of the written file, and say whether it went.

    A failure changes nothing else: the local file is written, the sync has succeeded, and the
    next successful sync pushes again.
    """
    try:
        publisher.publish(path)
    except Exception as err:
        # Only the type: a message could name the host.
        print(f"pushed: False ({type(err).__name__})")
        return
    print("pushed: True")


def run(
    store: SecretStore,
    open_session: Callable[[str], CycleSource],
    out_path: Path,
    now: datetime,
    today: date,
    publisher: Publisher | None = None,
) -> int:
    tokens = store.get(GARMIN_TOKENS)
    if tokens is None:
        print("synced: False (no tokens: run import-tokens)")
        return EXIT_SETUP
    try:
        outcome = run_sync(open_session(tokens), store, out_path, now, today)
    except GarminAuthError:
        print("synced: False (Garmin refused the session: log in again, then import-tokens)")
        return EXIT_SESSION
    except GarminRateLimitError:
        print("synced: False (rate limited by Garmin: not retrying)")
        return EXIT_RATE_LIMITED
    except Exception as err:
        # Only the type: a message could contain a value.
        print(f"synced: False ({type(err).__name__})")
        return EXIT_ERROR
    if outcome is Outcome.NO_KEY:
        print("synced: False (no data key: run init-key)")
        return EXIT_SETUP
    print("synced: True")
    if publisher is not None:
        push(publisher, out_path)
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cycle_sync")
    parser.add_argument("command", choices=["import-tokens", "init-key", "run", "show-key"])
    command = parser.parse_args(argv).command

    store = KeychainStore()
    if command == "import-tokens":
        return import_tokens(store, TOKEN_DIR)
    if command == "init-key":
        return init_key(store)
    if command == "show-key":
        return show_key(store, sys.stdout, lambda: input("Type SHOW to print the key: ").strip())
    target = os.environ.get(TARGET_ENV)
    return run(
        store,
        lambda tokens: GarminReader.from_tokens(tokens),
        DEFAULT_PATH,
        datetime.now(UTC),
        date.today(),
        SftpPublisher(target) if target else None,
    )


if __name__ == "__main__":
    sys.exit(main())
