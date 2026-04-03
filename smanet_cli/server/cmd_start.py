"""
smanet server start [--config PATH] [--host] [--port] [--udp] [--discovery]
"""
import socket
import sys
import threading
from pathlib import Path
from smanet.transport.transport import recv_packet
from smanet.crypto.identity import generate_identity
from smanet.core.node import Node
from smanet.access.config import load_policy
from smanet_cli.server.serve_connection import serve_connection_tcp


def add_parser(subparsers):
    p = subparsers.add_parser("start", help="Start S-MANET server")
    p.add_argument("--config", "-c", default="config/config.yaml", help="Policy config (YAML or JSON)")
    p.add_argument("--host", default="0.0.0.0", help="Bind host")
    p.add_argument("--port", "-p", type=int, default=9001, help="Bind port")
    p.add_argument("--udp", action="store_true", help="Use UDP")
    p.add_argument("--username", "-u", default="server", help="Server username")
    p.add_argument("--discovery", action="store_true", help="Respond to discovery probes on local subnet")
    p.set_defaults(func=run)


def run(args) -> int:
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = Path.cwd() / config_path
    if not config_path.exists():
        config_path = Path(args.config)
    if not config_path.exists():
        print("[server] Config not found:", args.config, file=sys.stderr)
        print("[server] Copy config/example.yaml to config/config.yaml and set share_root + rules.", file=sys.stderr)
        return 1
    policy = load_policy(config_path)
    print("[server] policy loaded, share_root:", policy.share_root)
    my_priv, my_pub, my_id = generate_identity()
    print("[server] username:", args.username, "| node_id:", my_id.hex()[:16] + "...")
    node = Node(node_id=my_id, private_key=my_priv, public_key=my_pub, policy=policy, username=args.username)
    discovery_thread = None
    if getattr(args, "discovery", False):
        try:
            from smanet.discovery.broadcast import start_responder
            discovery_thread = threading.Thread(
                target=start_responder,
                args=(args.host, args.port, args.username),
                daemon=True,
            )
            discovery_thread.start()
            print("[server] discovery responder enabled")
        except ImportError:
            print("[server] discovery not available, run without --discovery", file=sys.stderr)
    use_udp = getattr(args, "udp", False)
    if use_udp:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((args.host, args.port))
        print("[server] UDP listening on", args.host, args.port)
        while True:
            raw, addr = recv_packet(sock)
            if not raw:
                continue
            conn = (sock, addr)
            if node.get_session(conn) is not None:
                node.handle_packet(conn, raw)
            else:
                session = node.accept(conn, first_raw=raw)
                if session is not None:
                    name = (session.peer_username or "").strip() or "(no name)"
                    addr_str = f"{addr[0]}:{addr[1]}" if session.peer_addr else str(addr)
                    print("[server]", name, "connected at", addr_str)
                    devs = node.list_connected_devices()
                    if len(devs) > 1:
                        print("[server] connected devices:", ", ".join(d[0] for d in devs))
    else:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((args.host, args.port))
        sock.listen(5)
        print("[server] TCP listening on", args.host, args.port)
        while True:
            conn, addr = sock.accept()
            print("[server] connection from", addr)
            t = threading.Thread(target=serve_connection_tcp, args=(conn, node))
            t.daemon = True
            t.start()
    return 0


