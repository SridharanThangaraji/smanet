import struct
from smanet.protocol.packet import Packet
from smanet.protocol.messages import HELLO, KEY_EXCHANGE
from smanet.protocol.hello_payload import build_hello_payload, parse_hello_payload
from smanet.core.session import SessionState
from smanet.crypto.crypto import (
    sign,
    verify,
    generate_x25519_keypair,
    x25519_shared_secret,
    hkdf_derive_key,
)


class HandshakeError(Exception):
    pass


def build_hello(
    session,
    public_key: bytes,
    sign_key: bytes,
    username: str = "",
    mac: bytes | None = None,
) -> Packet:
    payload = build_hello_payload(username, public_key, mac)
    seq = session.next_seq()
    payload_len = len(payload)
    timestamp = int(__import__("time").time() * 1000)
    header = struct.pack(
        Packet.HEADER_FMT,
        1,
        HELLO,
        0,
        Packet.HEADER_SIZE,
        session.local_id,
        session.peer_id,
        seq,
        timestamp,
        payload_len,
    )
    to_sign = header + payload
    sig = sign(to_sign, sign_key)
    return Packet(
        version=1,
        msg_type=HELLO,
        flags=0,
        src_id=session.local_id,
        dst_id=session.peer_id,
        seq=seq,
        payload=payload,
        mac=sig,
        timestamp=timestamp,
    )


def verify_hello(raw_body: bytes, packet: Packet) -> bool:
    if len(packet.mac) != 64:
        return False
    parsed = parse_hello_payload(packet.payload)
    if not parsed:
        return False
    _username, pubkey, _mac = parsed
    to_verify = raw_body[: Packet.HEADER_SIZE + len(packet.payload)]
    return verify(to_verify, packet.mac, pubkey)


def handle_hello(session, packet: Packet):
    parsed = parse_hello_payload(packet.payload)
    if parsed:
        session.peer_username, session.peer_pubkey, session.peer_mac = parsed
    else:
        if len(packet.payload) == 32:
            session.peer_username = ""
            session.peer_pubkey = packet.payload
            session.peer_mac = None
    session.state = SessionState.HANDSHAKE


def build_key_exchange(session) -> Packet:
    eph_priv, eph_pub = generate_x25519_keypair()
    session.eph_priv = eph_priv
    session.eph_pub = eph_pub
    return Packet(
        version=1,
        msg_type=KEY_EXCHANGE,
        flags=0,
        src_id=session.local_id,
        dst_id=session.peer_id,
        seq=session.next_seq(),
        payload=eph_pub,
    )


def handle_key_exchange(session, packet: Packet):
    session.peer_eph_pub = packet.payload
    if session.eph_priv is None or session.peer_eph_pub is None:
        return
    shared = x25519_shared_secret(session.eph_priv, session.peer_eph_pub)
    session.session_key = hkdf_derive_key(shared)
    session.state = SessionState.SECURE
