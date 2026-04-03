"""
Client handshake and send/recv helpers (shared by connect, get, list).
"""
import socket
from smanet.transport.transport import send_packet, recv_packet
from smanet.protocol.packet import Packet
from smanet.protocol.messages import HELLO, KEY_EXCHANGE
from smanet.protocol.handshake import (
    build_hello,
    build_key_exchange,
    handle_hello,
    handle_key_exchange,
    verify_hello,
)
from smanet.protocol.secure_packet import build_secure_packet, parse_secure_packet
from smanet.crypto.identity import node_id_from_pubkey
from smanet.core.session import Session, SessionState


def client_handshake(sock, session: Session, my_priv: bytes, my_pub: bytes, username: str = "client") -> bool:
    hello_pkt = build_hello(session, my_pub, my_priv, username=username)
    send_packet(sock, hello_pkt.serialize()[4:])
    raw, _ = recv_packet(sock)
    if not raw:
        return False
    pkt = Packet.parse(raw)
    if pkt.msg_type != HELLO:
        return False
    if not verify_hello(raw, pkt):
        return False
    handle_hello(session, pkt)
    session.peer_id = node_id_from_pubkey(session.peer_pubkey)
    raw, _ = recv_packet(sock)
    if not raw:
        return False
    pkt = Packet.parse(raw)
    if pkt.msg_type != KEY_EXCHANGE:
        return False
    keyx_pkt = build_key_exchange(session)
    handle_key_exchange(session, pkt)
    send_packet(sock, keyx_pkt.serialize()[4:])
    return session.state == SessionState.SECURE


def send_request(sock, session: Session, msg_type: int, payload: bytes) -> None:
    body = build_secure_packet(session, msg_type, payload)
    send_packet(sock, body)


def recv_response_or_data(sock, session: Session) -> tuple[int, bytes] | None:
    raw, _ = recv_packet(sock)
    if not raw:
        return None
    result = parse_secure_packet(session, raw)
    if result is None:
        return None
    pkt, _ = result
    return (pkt.msg_type, pkt.payload)


def open_socket(host: str, port: int, udp: bool = False):
    if udp:
        from smanet.transport.udp import open_connection as udp_connect
        return udp_connect(host, port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((host, port))
    return sock
