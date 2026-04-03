"""
Helpers to send/receive SECURE packets with AEAD.
"""
import struct
from smanet.protocol.packet import Packet
from smanet.crypto.crypto import encrypt_aead, decrypt_aead, nonce_from_seq, CryptoError


def build_secure_packet(session, msg_type: int, plaintext_payload: bytes) -> bytes:
    seq = session.next_seq()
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
        len(plaintext_payload),
    )
    ciphertext, tag = encrypt_aead(
        plaintext_payload, session.session_key, nonce, aad=header
    )
    pkt = Packet(
        version=1,
        msg_type=msg_type,
        flags=0,
        src_id=session.local_id,
        dst_id=session.peer_id,
        seq=seq,
        payload=ciphertext,
        mac=tag,
    )
    return pkt.serialize()[4:]


def parse_secure_packet(session, raw_body: bytes) -> tuple[Packet, bytes] | None:
    try:
        pkt = Packet.parse(raw_body)
    except Exception:
        return None
    if pkt.seq <= session.last_recv_seq:
        return None
    try:
        nonce = nonce_from_seq(pkt.seq)
        header = raw_body[: Packet.HEADER_SIZE]
        plaintext = decrypt_aead(
            pkt.payload, pkt.mac, session.session_key, nonce, aad=header
        )
    except CryptoError:
        return None
    session.last_recv_seq = pkt.seq
    pkt.payload = plaintext
    return (pkt, raw_body)
