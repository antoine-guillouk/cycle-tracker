"""Where the sync keeps its two secrets: the Garmin session tokens and the data encryption key.

Adapter around the macOS Keychain (through ``keyring``, so secrets never appear in process
arguments). ``MemoryStore`` is the in-process stand-in used by tests.
"""

from typing import Protocol

import keyring

SERVICE = "cycle-tracker"
GARMIN_TOKENS = "garmin-tokens"
DATA_KEY = "data-key"


class SecretStore(Protocol):
    def get(self, name: str) -> str | None: ...

    def set(self, name: str, value: str) -> None: ...


class KeychainStore:
    def get(self, name: str) -> str | None:
        return keyring.get_password(SERVICE, name)

    def set(self, name: str, value: str) -> None:
        keyring.set_password(SERVICE, name, value)


class MemoryStore:
    def __init__(self, values: dict[str, str] | None = None) -> None:
        self._values = dict(values or {})

    def get(self, name: str) -> str | None:
        return self._values.get(name)

    def set(self, name: str, value: str) -> None:
        self._values[name] = value
