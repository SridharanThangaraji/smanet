"""smanet client list <path>"""
import sys
from smanet.protocol.messages import REQUEST, RESPONSE
from smanet.file_transfer.client import build_list_dir_request, parse_response_payload
from smanet.file_transfer.wire import STATUS_OK, STATUS_DENIED, STATUS_NOT_FOUND, STATUS_ERROR, ENTRY_DIR
from smanet_cli.client.handshake import client_handshake, send_request, recv_response_or_data, open_socket
from smanet.crypto.identity import generate_identity
from smanet.core.session import Session

def run_list(sock, session, path):
    tid, req_payload = build_list_dir_request(path)
    send_request(sock, session, REQUEST, req_payload)
    out = recv_response_or_data(sock, session)
    if out is None:
        print("error: no response", file=sys.stderr)
        return 1
    msg_type, payload = out
    if msg_type != RESPONSE:
        print("error: expected RESPONSE", file=sys.stderr)
        return 1
    resp = parse_response_payload(payload)
    if resp.status == STATUS_DENIED:
        print("error: access denied", file=sys.stderr)
        return 1
    if resp.status == STATUS_NOT_FOUND:
        print("error: not found", file=sys.stderr)
        return 1
    if resp.status == STATUS_ERROR:
        print("error:", resp.reason or "server error", file=sys.stderr)
        return 1
    if resp.status != STATUS_OK or resp.entries is None:
        print("error: invalid response", file=sys.stderr)
        return 1
    for typ, name in resp.entries:
        prefix = "d" if typ == ENTRY_DIR else "f"
        print(prefix, name)
    return 0

def add_parser(subparsers):
    p = subparsers.add_parser("list", help="List directory on server")
    p.add_argument("path", help="Remote path")
    p.add_argument("--host", "-H", default="127.0.0.1")
    p.add_argument("--port", "-p", type=int, default=9001)
    p.add_argument("--udp", action="store_true")
    p.add_argument("--username", "-u", default="client")
    p.set_defaults(func=run)

def run(args):
    my_priv, my_pub, my_id = generate_identity()
    session = Session(local_id=my_id, peer_id=b"\x00" * 32)
    session.local_username = args.username
    sock = open_socket(args.host, args.port, getattr(args, "udp", False))
    try:
        if not client_handshake(sock, session, my_priv, my_pub, args.username):
            print("error: handshake failed", file=sys.stderr)
            return 1
        return run_list(sock, session, args.path)
    finally:
        sock.close()
