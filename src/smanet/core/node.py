"""
Node: identity, session storage, accept (server handshake), and REQUEST dispatch.
"""
import struct
from smanet.core.session import Session, SessionState
from smanet.protocol.packet import Packet
from smanet.protocol.messages import HELLO, KEY_EXCHANGE, REQUEST
from smanet.protocol.handshake import (
    build_hello,
    handle_hello,
    verify_hello,
    build_key_exchange,
    handle_key_exchange,
)
from smanet.transport.transport import send_packet, recv_packet, conn_key
from smanet.crypto.crypto import encrypt_aead, decrypt_aead, nonce_from_seq, CryptoError


class Node:
    def __init__(
        self,
        node_id: bytes,
        private_key: bytes,
        public_key: bytes,
        policy=None,
        username: str = "",
    ):
        self.node_id = node_id
        self.private_key = private_key
        self.public_key = public_key
        self.policy = policy
        self.username = username or ""
        self._connections: dict = {}

    def connect(self, address):
        raise NotImplementedError

    def _send_packet(self, conn, session, msg_type: int, payload: bytes) -> None:
        seq = session.next_seq()
        if session.session_key:
            nonce = nonce_from_seq(seq)
            header = struct.pack(
                Packet.HEADER_FMT,
                1,
                msg_type,
                0,
                Packet.HEADER_SIZE,
                session.local_id,
                session.peer_id,
                seq,
                int(__import__("time").time() * 1000),
                len(payload),
            )
            ciphertext, tag = encrypt_aead(payload, session.session_key, nonce, aad=header)
            payload = ciphertext
            mac = tag
        else:
            mac = b""
        pkt = Packet(
            version=1,
            msg_type=msg_type,
            flags=0,
            src_id=session.local_id,
            dst_id=session.peer_id,
            seq=seq,
            payload=payload,
            mac=mac,
        )
        body = pkt.serialize()[4:]
        send_packet(conn, body)

    def accept(self, conn, first_raw: bytes | None = None) -> Session | None:
        raw = first_raw
        if raw is None:
            raw, _ = recv_packet(conn)
        if not raw:
            return None
        try:
            pkt = Packet.parse(raw)
        except Exception:
            return None
        if pkt.msg_type != HELLO:
            return None
        if not verify_hello(raw, pkt):
            return None
        peer_id = pkt.src_id
        session = Session(local_id=self.node_id, peer_id=peer_id)
        session.state = SessionState.TCP_CONNECTED
        handle_hello(session, pkt)
        if isinstance(conn, tuple) and len(conn) > 1:
            session.peer_addr = conn[1]
        else:
            try:
                session.peer_addr = conn.getpeername()
            except OSError:
                session.peer_addr = None
        hello_pkt = build_hello(session, self.public_key, self.private_key, self.username)
        send_packet(conn, hello_pkt.serialize()[4:])
        keyx_pkt = build_key_exchange(session)
        send_packet(conn, keyx_pkt.serialize()[4:])
        raw2, _ = recv_packet(conn)
        if not raw2:
            return None
        try:
            pkt2 = Packet.parse(raw2)
        except Exception:
            return None
        if pkt2.msg_type != KEY_EXCHANGE:
            return None
        handle_key_exchange(session, pkt2)
        self._connections[conn_key(conn)] = (conn, session)
        return session

    def handle_packet(self, conn, raw: bytes) -> bool:
        key = conn_key(conn)
        if key not in self._connections:
            return False
        conn, session = self._connections[key]
        if session.state != SessionState.SECURE:
            return False
        try:
            pkt = Packet.parse(raw)
        except Exception:
            return False
        if pkt.seq <= session.last_recv_seq:
            return False
        payload = pkt.payload
        if session.session_key:
            try:
                nonce = nonce_from_seq(pkt.seq)
                header = raw[: Packet.HEADER_SIZE]
                payload = decrypt_aead(pkt.payload, pkt.mac, session.session_key, nonce, aad=header)
            except CryptoError:
                return False
            session.last_recv_seq = pkt.seq
        if pkt.msg_type != REQUEST:
            return False
        if not self.policy:
            return True
        from smanet.file_transfer.server import handle_request

        def send_cb(sess, msg_type: int, payload_bytes: bytes) -> None:
            self._send_packet(conn, sess, msg_type, payload_bytes)

        handle_request(session, payload, self.policy, send_cb)
        return True

    def get_session(self, conn):
        entry = self._connections.get(conn_key(conn))
        return entry[1] if entry else None

    def remove_connection(self, conn) -> None:
        self._connections.pop(conn_key(conn), None)

    def list_connected_devices(self) -> list[tuple[str, tuple | None, bytes | None]]:
        out = []
        for (_conn, session) in self._connections.values():
            name = (session.peer_username or "").strip() or "(no name)"
            out.append((name, session.peer_addr, session.peer_id))
        return out
