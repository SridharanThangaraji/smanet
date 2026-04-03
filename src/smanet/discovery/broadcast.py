"""
UDP broadcast discovery: send probe to subnet, servers reply with name and listen port.
Magic + version in probe; reply: magic + name + port. No crypto (best-effort; security after connect).
"""
import socket
import struct
from smanet.discovery.types import DiscoveredNode

MAGIC = b"SMANET"
VERSION = 1
PROBE = MAGIC + struct.pack("!B", VERSION)
REPLY_FMT = "!B"  # name_len
MAX_NAME = 256
BROADCAST_PORT = 9000
DEFAULT_DISCOVERY_PORT = 9000


def _broadcast_addr() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        addr = s.getsockname()[0]
        s.close()
    except Exception:
        addr = "127.0.0.1"
    parts = addr.split(".")
    if len(parts) == 4:
        return ".".join(parts[:3]) + ".255"
    return "255.255.255.255"


def discover_nodes(timeout: float = 2.0, listen_port: int = BROADCAST_PORT) -> list[DiscoveredNode]:
    """
    Send probe(s) to subnet broadcast, collect replies. Return list of DiscoveredNode.
    """
    results: list[DiscoveredNode] = []
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    try:
        sock.bind(("", listen_port + 100))
        sock.settimeout(timeout)
        bcast = _broadcast_addr()
        for _ in range(2):
            sock.sendto(PROBE, (bcast, listen_port))
        seen: set[tuple[str, int]] = set()
        while True:
            try:
                msg, addr = sock.recvfrom(512)
            except socket.timeout:
                break
            if len(msg) < len(MAGIC) + 1:
                continue
            if msg[: len(MAGIC)] != MAGIC:
                continue
            off = len(MAGIC)
            name_len = msg[off]
            off += 1
            if name_len > MAX_NAME or off + name_len + 2 > len(msg):
                continue
            name = msg[off : off + name_len].decode("utf-8", errors="replace").strip()
            off += name_len
            port = struct.unpack_from("!H", msg, off)[0]
            key = (addr[0], port)
            if key not in seen:
                seen.add(key)
                results.append(DiscoveredNode(name=name or "(unnamed)", address=addr[0], port=port))
    finally:
        sock.close()
    return results


def start_responder(bind_host: str, listen_port: int, server_name: str, discovery_port: int = BROADCAST_PORT) -> None:
    """
    Run UDP listener that replies to discovery probes with server name and listen_port.
    Bind to discovery_port; reply to each PROBE with magic + name + listen_port.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.bind(("", discovery_port))
    name_bytes = server_name.encode("utf-8")[:MAX_NAME]
    reply = MAGIC + struct.pack("!B", len(name_bytes)) + name_bytes + struct.pack("!H", listen_port)
    while True:
        try:
            msg, addr = sock.recvfrom(256)
        except Exception:
            break
        if len(msg) >= len(MAGIC) + 1 and msg[: len(MAGIC)] == MAGIC:
            sock.sendto(reply, addr)
