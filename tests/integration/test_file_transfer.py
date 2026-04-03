"""
Integration tests: server with policy, two client identities; GET_FILE and LIST_DIR with strong crypto.
"""
import socket
import threading
import tempfile
from pathlib import Path

from smanet.crypto.identity import generate_identity, node_id_from_pubkey
from smanet.core.session import Session, SessionState
from smanet.core.node import Node
from smanet.access.policy import Policy, Rule
from smanet.transport.transport import send_packet, recv_packet
from smanet.protocol.packet import Packet
from smanet.protocol.messages import HELLO, KEY_EXCHANGE, REQUEST, RESPONSE, DATA
from smanet.protocol.handshake import (
    build_hello,
    build_key_exchange,
    handle_hello,
    handle_key_exchange,
    verify_hello,
)
from smanet.protocol.secure_packet import build_secure_packet, parse_secure_packet
from smanet.file_transfer.client import (
    build_get_file_request,
    build_list_dir_request,
    parse_response_payload,
    parse_data_payload,
    TransferState,
    reassemble_file,
)
from smanet.file_transfer.wire import STATUS_OK, STATUS_DENIED


def client_handshake(sock, session, my_priv, my_pub):
    hello_pkt = build_hello(session, my_pub, my_priv)
    send_packet(sock, hello_pkt.serialize()[4:])
    raw, _ = recv_packet(sock)
    assert raw
    pkt = Packet.parse(raw)
    assert pkt.msg_type == HELLO
    assert verify_hello(raw, pkt)
    handle_hello(session, pkt)
    session.peer_id = node_id_from_pubkey(session.peer_pubkey)
    raw, _ = recv_packet(sock)
    assert raw
    pkt = Packet.parse(raw)
    assert pkt.msg_type == KEY_EXCHANGE
    keyx_pkt = build_key_exchange(session)
    handle_key_exchange(session, pkt)
    send_packet(sock, keyx_pkt.serialize()[4:])
    assert session.state == SessionState.SECURE


def send_request(sock, session, payload):
    body = build_secure_packet(session, REQUEST, payload)
    send_packet(sock, body)


def recv_pkt(sock, session):
    raw, _ = recv_packet(sock)
    if not raw:
        return None
    result = parse_secure_packet(session, raw)
    if result is None:
        return None
    pkt, _ = result
    return pkt


def run_server(sock, node, done):
    try:
        while not done.is_set():
            conn, _ = sock.accept()
            session = node.accept(conn)
            if session is None:
                conn.close()
                continue
            while not done.is_set():
                raw, _ = recv_packet(conn)
                if not raw:
                    break
                node.handle_packet(conn, raw)
            node.remove_connection(conn)
            conn.close()
    except OSError:
        pass


def test_file_transfer_access_control():
    with tempfile.TemporaryDirectory() as share:
        (Path(share) / "public").mkdir()
        (Path(share) / "restricted").mkdir()
        (Path(share) / "public" / "foo.txt").write_text("hello public")
        (Path(share) / "restricted" / "bar.txt").write_text("secret")

        server_priv, server_pub, server_id = generate_identity()
        a_priv, a_pub, id_a = generate_identity()
        b_priv, b_pub, id_b = generate_identity()

        policy = Policy(
            share_root=share,
            rules=[
                Rule(path_prefix="/public", allow_read=True, allow_list=True, node_id=id_a),
                Rule(path_prefix="/public", allow_read=True, allow_list=True, node_id=id_b),
                Rule(path_prefix="/restricted", allow_read=True, allow_list=True, node_id=id_b),
            ],
        )
        node = Node(server_id, server_priv, server_pub, policy=policy)

        listen = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listen.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listen.bind(("127.0.0.1", 0))
        port = listen.getsockname()[1]
        listen.listen(2)
        done = threading.Event()
        t = threading.Thread(target=run_server, args=(listen, node, done))
        t.daemon = True
        t.start()

        # Client A
        sock_a = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_a.connect(("127.0.0.1", port))
        sess_a = Session(local_id=id_a, peer_id=server_id)
        client_handshake(sock_a, sess_a, a_priv, a_pub)

        tid, req = build_list_dir_request("public")
        send_request(sock_a, sess_a, req)
        pkt = recv_pkt(sock_a, sess_a)
        assert pkt and pkt.msg_type == RESPONSE
        resp = parse_response_payload(pkt.payload)
        assert resp.status == STATUS_OK
        assert resp.entries
        names = [e[1] for e in resp.entries]
        assert "foo.txt" in names

        tid, req = build_get_file_request("public/foo.txt")
        send_request(sock_a, sess_a, req)
        pkt = recv_pkt(sock_a, sess_a)
        assert pkt and pkt.msg_type == RESPONSE
        resp = parse_response_payload(pkt.payload)
        assert resp.status == STATUS_OK
        assert resp.file_size == 12
        state = TransferState(tid)
        while True:
            pkt = recv_pkt(sock_a, sess_a)
            if not pkt:
                break
            if pkt.msg_type == DATA:
                d = parse_data_payload(pkt.payload)
                if d.transfer_id == tid:
                    state.add_chunk(d.chunk_index, d.payload, d.flags)
                    if state.done:
                        break
        assert reassemble_file(state) == b"hello public"

        tid, req = build_get_file_request("restricted/bar.txt")
        send_request(sock_a, sess_a, req)
        pkt = recv_pkt(sock_a, sess_a)
        assert pkt and pkt.msg_type == RESPONSE
        resp = parse_response_payload(pkt.payload)
        assert resp.status == STATUS_DENIED

        sock_a.close()

        # Client B
        sock_b = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock_b.connect(("127.0.0.1", port))
        sess_b = Session(local_id=id_b, peer_id=server_id)
        client_handshake(sock_b, sess_b, b_priv, b_pub)

        tid, req = build_get_file_request("restricted/bar.txt")
        send_request(sock_b, sess_b, req)
        pkt = recv_pkt(sock_b, sess_b)
        assert pkt and pkt.msg_type == RESPONSE
        resp = parse_response_payload(pkt.payload)
        assert resp.status == STATUS_OK
        state = TransferState(tid)
        while True:
            pkt = recv_pkt(sock_b, sess_b)
            if not pkt:
                break
            if pkt.msg_type == DATA:
                d = parse_data_payload(pkt.payload)
                if d.transfer_id == tid:
                    state.add_chunk(d.chunk_index, d.payload, d.flags)
                    if state.done:
                        break
        assert reassemble_file(state) == b"secret"

        sock_b.close()

        done.set()
        listen.close()
    print("File transfer integration test OK")


if __name__ == "__main__":
    test_file_transfer_access_control()
