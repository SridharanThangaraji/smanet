"""Unit tests for HELLO payload (username + pubkey + optional MAC)."""
from smanet.protocol.hello_payload import (
    build_hello_payload,
    parse_hello_payload,
    PUBKEY_LEN,
    MAC_LEN,
)


def test_roundtrip_username_pubkey():
    username = "alice"
    pubkey = b"p" * PUBKEY_LEN
    payload = build_hello_payload(username, pubkey, None)
    parsed = parse_hello_payload(payload)
    assert parsed is not None
    u, p, m = parsed
    assert u == username
    assert p == pubkey
    assert m is None


def test_roundtrip_with_mac():
    payload = build_hello_payload("bob", b"b" * PUBKEY_LEN, b"\x01" * MAC_LEN)
    parsed = parse_hello_payload(payload)
    assert parsed is not None
    assert parsed[0] == "bob"
    assert parsed[2] == b"\x01" * MAC_LEN


def test_legacy_32_byte():
    raw_pubkey = b"x" * 32
    parsed = parse_hello_payload(raw_pubkey)
    assert parsed is not None
    assert parsed[0] == ""
    assert parsed[1] == raw_pubkey
    assert parsed[2] is None


if __name__ == "__main__":
    test_roundtrip_username_pubkey()
    test_roundtrip_with_mac()
    test_legacy_32_byte()
    print("HELLO payload tests OK")
