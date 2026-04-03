"""
HELLO payload format: unique username + pubkey (+ optional MAC).
Single S-MANET identity: everyone carries a unique username; IP/MAC used behind the scenes.
"""
import struct

PUBKEY_LEN = 32
MAC_LEN = 6
MAX_USERNAME_LEN = 256


def parse_hello_payload(payload: bytes) -> tuple[str, bytes, bytes | None] | None:
    """
    Parse HELLO payload. Returns (username, pubkey_32, mac_6_or_None) or None if invalid.
    Format: username_len(2) + username(utf8) + pubkey(32) + optional mac(6).
    Legacy: if payload is exactly 32 bytes, treat as pubkey only (username "").
    """
    if len(payload) == PUBKEY_LEN:
        return ("", payload, None)
    if len(payload) < 2 + PUBKEY_LEN:
        return None
    username_len = struct.unpack_from("!H", payload, 0)[0]
    if username_len > MAX_USERNAME_LEN or 2 + username_len + PUBKEY_LEN > len(payload):
        return None
    try:
        username = payload[2 : 2 + username_len].decode("utf-8")
    except UnicodeDecodeError:
        return None
    pubkey = payload[2 + username_len : 2 + username_len + PUBKEY_LEN]
    peer_mac = None
    if len(payload) >= 2 + username_len + PUBKEY_LEN + MAC_LEN:
        peer_mac = payload[2 + username_len + PUBKEY_LEN : 2 + username_len + PUBKEY_LEN + MAC_LEN]
    return (username, pubkey, peer_mac)


def build_hello_payload(username: str, public_key: bytes, mac: bytes | None = None) -> bytes:
    """Build HELLO payload: username_len(2) + username + pubkey(32) + optional mac(6)."""
    if len(public_key) != PUBKEY_LEN:
        raise ValueError("public_key must be 32 bytes")
    uname = username.encode("utf-8")[:MAX_USERNAME_LEN]
    payload = struct.pack("!H", len(uname)) + uname + public_key
    if mac is not None and len(mac) == MAC_LEN:
        payload += mac
    return payload
