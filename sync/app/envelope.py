"""Authenticated encryption of the data file shared between the sync and the web app.

Pure functions: no I/O, no key storage. The byte layout is specified in docs/contract.md and must
stay readable by the browser's WebCrypto (AES-256-GCM).

    envelope = version (1 byte) | nonce (12 bytes) | ciphertext + GCM tag
"""

import base64
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VERSION = 1
KEY_BYTES = 32
NONCE_BYTES = 12
TAG_BYTES = 16


class EnvelopeError(Exception):
    """The envelope or the key is malformed, or the data fails authentication.

    Messages never contain data or key material.
    """


def generate_key() -> bytes:
    return os.urandom(KEY_BYTES)


def encode_key(key: bytes) -> str:
    """Key as unpadded base64url, the form used to move it to the browser."""
    _check_key(key)
    return base64.urlsafe_b64encode(key).rstrip(b"=").decode("ascii")


def decode_key(text: str) -> bytes:
    try:
        key = base64.urlsafe_b64decode(text.strip() + "=" * (-len(text.strip()) % 4))
    except ValueError as error:
        raise EnvelopeError("key is not valid base64url") from error
    _check_key(key)
    return key


def seal(key: bytes, plaintext: bytes) -> bytes:
    """Encrypt with a fresh random nonce. The version byte is authenticated with the data."""
    _check_key(key)
    header = bytes([VERSION])
    nonce = os.urandom(NONCE_BYTES)
    return header + nonce + AESGCM(key).encrypt(nonce, plaintext, header)


def unseal(key: bytes, envelope: bytes) -> bytes:
    _check_key(key)
    if len(envelope) < 1 + NONCE_BYTES + TAG_BYTES:
        raise EnvelopeError("envelope is too short")
    header, nonce, body = envelope[:1], envelope[1 : 1 + NONCE_BYTES], envelope[1 + NONCE_BYTES :]
    if header[0] != VERSION:
        raise EnvelopeError("unsupported envelope version")
    try:
        return AESGCM(key).decrypt(nonce, body, header)
    except InvalidTag as error:
        raise EnvelopeError("authentication failed: wrong key or altered data") from error


def _check_key(key: bytes) -> None:
    if len(key) != KEY_BYTES:
        raise EnvelopeError(f"key must be {KEY_BYTES} bytes")
