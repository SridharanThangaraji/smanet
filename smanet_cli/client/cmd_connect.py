"""
smanet client connect <host> [port] — connect (optional interactive loop).
"""
import sys
from smanet_cli.client.handshake import client_handshake, open_socket
from smanet.crypto.identity import generate_identity
from smanet.core.session import Session


def add_parser(subparsers):
    p = subparsers.add_parser("connect", help="Connect to server (optionally interactive)")
    p.add_argument("host", help="Server host")
    p.add_argument("port", nargs="?", type=int, default=9001, help="Server port (default 9001)")
    p.add_argument("--udp", action="store_true", help="Use UDP")
    p.add_argument("--username", "-u", default="client", help="Client username")
    p.add_argument("--interactive", "-i", action="store_true", help="Interactive shell after connect")
    p.set_defaults(func=run)


def run(args) -> int:
    my_priv, my_pub, my_id = generate_identity()
    session = Session(local_id=my_id, peer_id=b"\x00" * 32)
    session.local_username = args.username
    sock = open_socket(args.host, args.port, getattr(args, "udp", False))
    try:
        if not client_handshake(sock, session, my_priv, my_pub, args.username):
            print("error: handshake failed", file=sys.stderr)
            return 1
        if getattr(args, "interactive", False):
            return run_interactive(sock, session, args)
        print("Connected. Use --interactive for get/list shell.", file=sys.stderr)
        return 0
    finally:
        sock.close()


def run_interactive(sock, session, args) -> int:
    from smanet_cli.client.cmd_get import run_get
    from smanet_cli.client.cmd_list import run_list
    while True:
        try:
            line = input("smanet> ").strip()
        except EOFError:
            break
        if not line or line in ("exit", "quit"):
            break
        parts = line.split(maxsplit=2)
        cmd = parts[0].lower()
        path = parts[1] if len(parts) > 1 else "/"
        extra = parts[2] if len(parts) > 2 else ""
        if cmd == "get":
            out = extra.split()[-1] if extra else None
            run_get(sock, session, path, out)
        elif cmd == "list":
            run_list(sock, session, path)
        elif cmd == "scan":
            from smanet_cli.client.cmd_scan import run as run_scan
            run_scan(args)
        else:
            print("Unknown command. Use get <path> [--output FILE], list <path>, exit")
    return 0
