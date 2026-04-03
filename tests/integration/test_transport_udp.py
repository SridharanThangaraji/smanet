"""
Integration test: handshake and one file transfer over UDP.
"""
import socket
import tempfile
import threading
from pathlib import Path

from smanet.crypto.identity import generate_identity, node_id_from_pubkey
from smanet.core.session import Session, SessionState
from smanet.core.node import Node
from smanet.access.policy import Policy, Rule
from smanet.transport.transport import send_packet, recv_packet
from smanet.transport.udp import recv_packet as udp_recv
from smanet.protocol.packet import Packet
from smanet.protocol.messages import HELLO, KEY_EXCHANGE, REQUEST, RESPONSE
from smanet.protocol.handshake import (
    build_hello,
    build_key_exchange,
    handle_hello,
    handle_key_exchange,
    verify_hello,
)
from smanet.protocol.secure_packet import build_secure_packet, parse_secure_packet
from smanet.file_transfer.client import build_get_file_request, parse_response_payload, TransferState, reassemble_file
from smanet.file_transfer.wire import STATUS_OK
from smanet.file_transfer.client import parse_data_payload


def client_handshake_udp(sock, session, my_priv, my_pub):
    send_packet(sock, build_hello(session, my_pub, my_priv).serialize()[4:])
    raw, _ = recv_packet(sock)
    assert raw
    pkt = Packet.parse(raw)
    assert pkt.msg_type == HELLO and verify_hello(raw, pkt)
    handle_hello(session, pkt)
    session.peer_id = node_id_from_pubkey(session.peer_pubkey)
    raw, _ = recv_packet(sock)
    assert raw and Packet.parse(raw).msg_type == KEY_EXCHANGE
    keyx = build_key_exchange(session)
    handle_key_exchange(session, Packet.parse(raw))
    send_packet(sock, keyx.serialize()[4:])
    assert session.state == SessionState.SECURE


def run_udp_server(sock, node, done):
    try:
        while not done.is_set():
            raw, addr = udp_recv(sock)
            if not raw:
                continue
            conn = (sock, addr)
            if node.get_session(conn) is not None:
                node.handle_packet(conn, raw)
            else:
                node.accept(conn, first_raw=raw)
    except OSError:
        pass


def test_udp_handshake_and_get():
    with tempfile.TemporaryDirectory() as share:
        (Path(share) / "f.txt").write_text("udp file")
        server_priv, server_pub, server_id = generate_identity()
        client_priv, client_pub, client_id = generate_identity()
        policy = Policy(share_root=share, rules=[Rule(path_prefix="/", allow_read=True, allow_list=True, node_id=client_id)])
        node = Node(server_id, server_priv, server_pub, policy=policy)

        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        done = threading.Event()
        t = threading.Thread(target=run_udp_server, args=(sock, node, done))
        t.daemon = True
        t.start()

        client_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        client_sock.connect(("127.0.0.1", port))
        session = Session(local_id=client_id, peer_id=server_id)
        client_handshake_udp(client_sock, session, client_priv, client_pub)

        tid, req = build_get_file_request("f.txt")
        send_packet(client_sock, build_secure_packet(session, REQUEST, req))
        raw, _ = recv_packet(client_sock)
        assert raw
        pkt, _ = parse_secure_packet(session, raw)
        assert pkt.msg_type == RESPONSE
        resp = parse_response_payload(pkt.payload)
        assert resp.status == STATUS_OK and resp.file_size == 8
        state = TransferState(tid)
        raw, _ = recv_packet(client_sock)
        assert raw
        result = parse_secure_packet(session, raw)
        assert result is not None, "Expected DATA packet (parse_secure_packet returned None)"
        pkt, _ = result
        assert pkt.msg_type == 0x05  # DATA
        d = parse_data_payload(pkt.payload)
        state.add_chunk(d.chunk_index, d.payload, d.flags)
        assert reassemble_file(state) == b"udp file"

        client_sock.close()
        done.set()
        sock.close()
    print("UDP transport test OK")


if __name__ == "__main__":
    test_udp_handshake_and_get()
