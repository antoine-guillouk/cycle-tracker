import pytest

from app.envelope import (
    NONCE_BYTES,
    EnvelopeError,
    decode_key,
    encode_key,
    generate_key,
    seal,
    unseal,
)

PLAINTEXT = b'{"example": "invented data"}'


def test_sealed_data_is_recovered_with_the_same_key() -> None:
    key = generate_key()
    assert unseal(key, seal(key, PLAINTEXT)) == PLAINTEXT


def test_sealing_twice_gives_different_envelopes() -> None:
    key = generate_key()
    assert seal(key, PLAINTEXT) != seal(key, PLAINTEXT)


def test_envelope_starts_with_the_version_then_the_nonce() -> None:
    envelope = seal(generate_key(), PLAINTEXT)
    assert envelope[0] == 1
    assert len(envelope) == 1 + NONCE_BYTES + len(PLAINTEXT) + 16


def test_unsealing_with_another_key_fails() -> None:
    envelope = seal(generate_key(), PLAINTEXT)
    with pytest.raises(EnvelopeError):
        unseal(generate_key(), envelope)


def test_a_flipped_bit_in_the_ciphertext_is_detected() -> None:
    key = generate_key()
    envelope = bytearray(seal(key, PLAINTEXT))
    envelope[-1] ^= 1
    with pytest.raises(EnvelopeError):
        unseal(key, bytes(envelope))


def test_a_changed_version_byte_is_rejected() -> None:
    key = generate_key()
    envelope = bytearray(seal(key, PLAINTEXT))
    envelope[0] = 2
    with pytest.raises(EnvelopeError, match="version"):
        unseal(key, bytes(envelope))


def test_a_truncated_envelope_is_rejected() -> None:
    key = generate_key()
    with pytest.raises(EnvelopeError, match="short"):
        unseal(key, seal(key, PLAINTEXT)[:10])


def test_a_key_of_the_wrong_length_is_rejected() -> None:
    with pytest.raises(EnvelopeError):
        seal(b"too short", PLAINTEXT)


def test_a_key_survives_the_text_round_trip() -> None:
    key = generate_key()
    assert decode_key(encode_key(key)) == key


def test_encoded_keys_are_url_safe_and_unpadded() -> None:
    text = encode_key(bytes(range(32)))
    assert "=" not in text and "+" not in text and "/" not in text


def test_error_messages_do_not_contain_the_key_or_the_data() -> None:
    key = generate_key()
    with pytest.raises(EnvelopeError) as error:
        unseal(generate_key(), seal(key, PLAINTEXT))
    assert encode_key(key) not in str(error.value)
    assert PLAINTEXT.decode() not in str(error.value)
