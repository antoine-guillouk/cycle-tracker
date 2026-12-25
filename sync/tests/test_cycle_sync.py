import io
import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest

from app.envelope import encode_key, generate_key, unseal
from app.garmin_client import GarminAuthError, GarminRateLimitError
from app.secret_store import DATA_KEY, GARMIN_TOKENS, MemoryStore
from scripts.cycle_sync import (
    EXIT_ERROR,
    EXIT_OK,
    EXIT_RATE_LIMITED,
    EXIT_SESSION,
    EXIT_SETUP,
    import_tokens,
    init_key,
    looks_like_tokens,
    run,
    show_key,
)

NOW = datetime(2026, 3, 10, 7, 30, tzinfo=UTC)
TODAY = date(2026, 3, 10)
# Invented token JSON: same shape as a real one, nothing else in common.
TOKENS = json.dumps({"di_token": "invented-access", "di_refresh_token": "invented-refresh"})


class Terminal(io.StringIO):
    def isatty(self) -> bool:
        return True


class FakeSession:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error

    def day(self, day: date) -> dict[str, Any]:
        return {"daySummary": {"predictedCycleLength": 28}}

    def calendar(self, start: date, end: date) -> dict[str, Any]:
        if self.error:
            raise self.error
        return {
            "cycleSummaries": [
                {
                    "startDate": "2026-03-03",
                    "periodLength": 5,
                    "fertileWindowStart": 10,
                    "lengthOfFertileWindow": 7,
                    "predictedCycle": False,
                }
            ]
        }

    def last_confirmed(self, day: date) -> dict[str, Any]:
        return {"periodStartDate": "2026-03-03"}

    def dump_tokens(self) -> str:
        return TOKENS


def ready_store() -> MemoryStore:
    return MemoryStore({DATA_KEY: encode_key(generate_key()), GARMIN_TOKENS: TOKENS})


# --- looks_like_tokens


def test_tokens_with_both_values_are_usable() -> None:
    assert looks_like_tokens(TOKENS)


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "[]",
        "{}",
        json.dumps({"di_token": "a"}),
        json.dumps({"di_token": "a", "di_refresh_token": ""}),
        json.dumps({"di_token": 1, "di_refresh_token": "b"}),
    ],
)
def test_anything_else_is_not_usable_tokens(text: str) -> None:
    assert not looks_like_tokens(text)


# --- init-key


def test_init_key_creates_a_key_once(capsys: pytest.CaptureFixture[str]) -> None:
    store = MemoryStore()
    assert init_key(store) == EXIT_OK
    created = store.get(DATA_KEY)
    assert created is not None
    assert "created: True" in capsys.readouterr().out
    assert init_key(store) == EXIT_OK
    assert store.get(DATA_KEY) == created
    assert "created: False" in capsys.readouterr().out


def test_init_key_does_not_print_the_key(capsys: pytest.CaptureFixture[str]) -> None:
    store = MemoryStore()
    init_key(store)
    key = store.get(DATA_KEY)
    assert key is not None
    assert key not in capsys.readouterr().out


# --- show-key


def test_show_key_refuses_when_output_is_not_a_terminal(
    capsys: pytest.CaptureFixture[str],
) -> None:
    store = ready_store()
    out = io.StringIO()
    assert show_key(store, out, lambda: "SHOW") == EXIT_ERROR
    key = store.get(DATA_KEY)
    assert key is not None
    assert out.getvalue() == ""
    assert key not in capsys.readouterr().err


def test_show_key_needs_the_confirmation_word() -> None:
    out = Terminal()
    assert show_key(ready_store(), out, lambda: "yes") == EXIT_ERROR
    assert out.getvalue() == ""


def test_show_key_prints_the_key_to_a_terminal_after_confirmation() -> None:
    store = ready_store()
    out = Terminal()
    assert show_key(store, out, lambda: "SHOW") == EXIT_OK
    assert out.getvalue().strip() == store.get(DATA_KEY)


def test_show_key_without_a_key_points_to_init_key() -> None:
    assert show_key(MemoryStore(), Terminal(), lambda: "SHOW") == EXIT_SETUP


# --- import-tokens


def test_import_tokens_moves_the_saved_tokens_into_the_store(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "garmin_tokens.json").write_text(TOKENS, encoding="utf-8")
    store = MemoryStore()
    assert import_tokens(store, tmp_path) == EXIT_OK
    assert store.get(GARMIN_TOKENS) == TOKENS
    output = capsys.readouterr().out
    assert "imported: True" in output
    assert "invented-refresh" not in output


def test_import_tokens_fails_cleanly_when_there_is_no_saved_session(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store = MemoryStore()
    assert import_tokens(store, tmp_path / "missing") == EXIT_SETUP
    assert store.get(GARMIN_TOKENS) is None
    assert "imported: False" in capsys.readouterr().out


def test_import_tokens_rejects_a_file_that_is_not_tokens(tmp_path: Path) -> None:
    (tmp_path / "garmin_tokens.json").write_text('{"di_token": "x"}', encoding="utf-8")
    store = MemoryStore()
    assert import_tokens(store, tmp_path) == EXIT_SETUP
    assert store.get(GARMIN_TOKENS) is None


# --- run


def test_run_syncs_and_reports_a_boolean(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "data.bin"
    code = run(ready_store(), lambda _tokens: FakeSession(), out, NOW, TODAY)
    assert code == EXIT_OK
    assert out.exists()
    assert capsys.readouterr().out.strip() == "synced: True"


def test_run_without_tokens_asks_for_import_tokens(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store = MemoryStore({DATA_KEY: encode_key(generate_key())})
    assert run(store, lambda _t: FakeSession(), tmp_path / "d.bin", NOW, TODAY) == EXIT_SETUP
    assert "import-tokens" in capsys.readouterr().out


def test_run_without_a_data_key_asks_for_init_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    store = MemoryStore({GARMIN_TOKENS: TOKENS})
    out = tmp_path / "d.bin"
    assert run(store, lambda _t: FakeSession(), out, NOW, TODAY) == EXIT_SETUP
    assert not out.exists()
    assert "init-key" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (GarminAuthError("refused"), EXIT_SESSION),
        (GarminRateLimitError("slow down"), EXIT_RATE_LIMITED),
        (RuntimeError("something else"), EXIT_ERROR),
    ],
)
def test_run_maps_each_failure_to_its_exit_code(
    tmp_path: Path, error: Exception, code: int
) -> None:
    session = FakeSession(error)
    assert run(ready_store(), lambda _t: session, tmp_path / "d.bin", NOW, TODAY) == code


def test_run_never_opens_the_session_twice_after_a_refusal(tmp_path: Path) -> None:
    opened: list[int] = []

    def open_session(_tokens: str) -> FakeSession:
        opened.append(1)
        return FakeSession(GarminAuthError("refused"))

    run(ready_store(), open_session, tmp_path / "d.bin", NOW, TODAY)
    assert len(opened) == 1


# --- run, with a push


class FakePublisher:
    """Stands in for the push to the Pi: records what the file held when it was handed over."""

    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.received: list[bytes] = []

    def publish(self, path: Path) -> None:
        self.received.append(path.read_bytes())
        if self.error:
            raise self.error


def test_run_pushes_the_file_once_it_is_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    key = generate_key()
    store = MemoryStore({DATA_KEY: encode_key(key), GARMIN_TOKENS: TOKENS})
    publisher = FakePublisher()
    out = tmp_path / "data.bin"
    assert run(store, lambda _t: FakeSession(), out, NOW, TODAY, publisher) == EXIT_OK
    assert publisher.received == [out.read_bytes()]
    assert json.loads(unseal(key, publisher.received[0]))["schema"] == 1
    assert capsys.readouterr().out.splitlines() == ["synced: True", "pushed: True"]


def test_a_failed_push_does_not_fail_the_sync_or_touch_the_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    secret = "host-name-that-must-not-show"
    publisher = FakePublisher(RuntimeError(secret))
    out = tmp_path / "data.bin"
    assert run(ready_store(), lambda _t: FakeSession(), out, NOW, TODAY, publisher) == EXIT_OK
    assert out.read_bytes() == publisher.received[0]
    output = capsys.readouterr().out
    assert output.splitlines() == ["synced: True", "pushed: False (RuntimeError)"]
    assert secret not in output


def test_nothing_is_pushed_when_the_sync_fails(tmp_path: Path) -> None:
    publisher = FakePublisher()
    session = FakeSession(RuntimeError("garmin unavailable"))
    out = tmp_path / "d.bin"
    assert run(ready_store(), lambda _t: session, out, NOW, TODAY, publisher) == EXIT_ERROR
    assert publisher.received == []


def test_nothing_is_pushed_without_a_data_key(tmp_path: Path) -> None:
    publisher = FakePublisher()
    store = MemoryStore({GARMIN_TOKENS: TOKENS})
    out = tmp_path / "d.bin"
    assert run(store, lambda _t: FakeSession(), out, NOW, TODAY, publisher) == EXIT_SETUP
    assert publisher.received == []


def test_run_prints_only_the_error_type_never_its_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    secret = "message-that-could-hold-a-value"
    session = FakeSession(RuntimeError(secret))
    run(ready_store(), lambda _t: session, tmp_path / "d.bin", NOW, TODAY)
    output = capsys.readouterr().out
    assert "RuntimeError" in output
    assert secret not in output
