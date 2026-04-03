"""
UDP transport: same wire format as TCP (4-byte big-endian length + body).
"""
import socket

MAX_DATAGRAM = 65535


def send_packet(sock: socket.socket, data: bytes, addr: tuple | None = None) -> None:
    msg = len(data).to_bytes(4, "big") + data
    if addr is not None:
        sock.sendto(msg, addr)
    else:
        sock.send(msg)


def recv_packet(sock: socket.socket, max_size: int = MAX_DATAGRAM) -> tuple[bytes | None, tuple | None]:
    try:
        msg, addr = sock.recvfrom(max_size)
    except (OSError, ConnectionResetError):
        return None, None
    if len(msg) < 4:
        return None, addr
    length = int.from_bytes(msg[:4], "big")
    if len(msg) != 4 + length:
        return None, addr
    return msg[4:], addr


def open_connection(host: str, port: int) -> socket.socket:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect((host, port))
    return s
