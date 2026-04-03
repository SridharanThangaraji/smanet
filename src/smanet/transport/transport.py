"""
Unified transport: same API for TCP and UDP.
Wire format: 4-byte big-endian length + body (one packet per TCP chunk or UDP datagram).
Connection: for TCP pass (sock,) or sock; for UDP pass (sock, addr) when sending to a specific peer.
"""
import socket
from smanet.transport import tcp, udp


def _normalize_conn(conn):
    """Return (sock, addr). conn is either sock or (sock,) or (sock, addr)."""
    if isinstance(conn, tuple):
        return conn[0], (conn[1] if len(conn) > 1 else None)
    return conn, None


def send_packet(conn, data: bytes) -> None:
    """
    Send one packet. conn is socket (TCP) or (sock, addr) for UDP server.
    For UDP client use (sock,) or sock (connected); addr not needed.
    """
    sock, addr = _normalize_conn(conn)
    if sock.type == socket.SOCK_DGRAM:
        udp.send_packet(sock, data, addr)
    else:
        tcp.send_packet(sock, data)


def recv_packet(conn):
    """
    Receive one packet. conn is socket or (sock,).
    Returns (data, addr). For TCP addr is None. For UDP addr is peer (sock, addr) form.
    """
    sock, _ = _normalize_conn(conn)
    if sock.type == socket.SOCK_DGRAM:
        data, addr = udp.recv_packet(sock)
        return (data, addr)
    data = tcp.recv_packet(sock)
    return (data, None)


def is_udp(conn) -> bool:
    sock, _ = _normalize_conn(conn)
    return sock.type == socket.SOCK_DGRAM


def conn_key(conn):
    """Stable key for connection dict: id(sock) for TCP, addr for UDP."""
    sock, addr = _normalize_conn(conn)
    if sock.type == socket.SOCK_DGRAM and addr is not None:
        return addr
    return id(sock)
