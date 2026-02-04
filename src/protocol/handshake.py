import os
from src.protocol.packet import Packet
from src.protocol.messages import HELLO, KEY_EXCHANGE
from src.core.session import SessionState

class HandshakeError(Exception):
    pass


def build_hello(session, public_key: bytes) -> Packet:
    return Packet(
        version=1,
        msg_type=HELLO,
        flags=0,
        src_id=session.local_id,
        dst_id=session.peer_id,
        seq=session.next_seq(),
        payload=public_key,
    )


def handle_hello(session, packet: Packet):
    # Store peer public key
    session.peer_pubkey = packet.payload
    session.state = SessionState.HANDSHAKE


def build_key_exchange(session) -> Packet:
    token = os.urandom(32)
    session.session_token = token

    return Packet(
        version=1,
        msg_type=KEY_EXCHANGE,
        flags=0,
        src_id=session.local_id,
        dst_id=session.peer_id,
        seq=session.next_seq(),
        payload=token,
    )


def handle_key_exchange(session, packet: Packet):
    session.session_token = packet.payload
    session.state = SessionState.SECURE

