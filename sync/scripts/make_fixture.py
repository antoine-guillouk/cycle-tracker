"""Regenerate the cross-language contract fixture from invented data.

Run from ``sync/``: ``uv run python -m scripts.make_fixture``. Writes to ``contract/fixtures/``:
the sealed envelope, the plaintext it must decrypt to, and the fake test key. None of it is real
data, and the key protects nothing. Prints booleans only.
"""

from datetime import UTC, date, datetime
from pathlib import Path

from app.cycle import Cycle
from app.envelope import encode_key, seal, unseal
from app.snapshot import build_snapshot, encode_snapshot

FIXTURES = Path(__file__).resolve().parents[2] / "contract" / "fixtures"
TEST_KEY = bytes(range(32))  # obviously fake: 00 01 02 ... 1f
SYNCED_AT = datetime(2026, 3, 5, 7, 30, tzinfo=UTC)

CYCLES = [
    Cycle(date(2026, 1, 4), 28, 5, 10, 7, predicted=False),
    Cycle(date(2026, 2, 1), 30, 6, 12, 6, predicted=False),
    Cycle(date(2026, 3, 3), 29, 5, None, 0, predicted=True),
]


def main() -> None:
    plaintext = encode_snapshot(build_snapshot(CYCLES, SYNCED_AT))
    envelope = seal(TEST_KEY, plaintext)
    FIXTURES.mkdir(parents=True, exist_ok=True)
    (FIXTURES / "demo.bin").write_bytes(envelope)
    (FIXTURES / "demo.plain.json").write_bytes(plaintext)
    (FIXTURES / "demo.key.txt").write_text(encode_key(TEST_KEY) + "\n", encoding="ascii")
    print("fixture written:", True)
    print("round trip ok:", unseal(TEST_KEY, envelope) == plaintext)


if __name__ == "__main__":
    main()
