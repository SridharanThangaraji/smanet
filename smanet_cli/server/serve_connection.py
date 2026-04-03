"""
Per-connection server logic: TCP thread and UDP packet handling.
"""
import sys
from smanet.transport.transport import recv_packet
from smanet.core.node import Node


def serve_connection_tcp(conn, node: Node) -> None:
    try:
        session = node.accept(conn)
        if session is None:
            conn.close()
            return
        name = (session.peer_username or "").strip() or "(no name)"
        addr_str = f"{session.peer_addr[0]}:{session.peer_addr[1]}" if session.peer_addr else "?"
        print("[server]", name, "connected at", addr_str)
        devs = node.list_connected_devices()
        if len(devs) > 1:
            print("[server] connected devices:", ", ".join(d[0] for d in devs))
        while True:
            raw, _ = recv_packet(conn)
            if not raw:
                break
            node.handle_packet(conn, raw)
    except Exception as e:
        print("[server] connection error:", e, file=sys.stderr)
    finally:
        node.remove_connection(conn)
        conn.close()
