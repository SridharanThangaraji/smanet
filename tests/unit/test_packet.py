from smanet.protocol.packet import Packet
from smanet.protocol.messages import HELLO
from smanet.crypto.identity import node_id_from_pubkey

def test_packet_roundtrip():
    src = node_id_from_pubkey(b"node-a")
    dst = node_id_from_pubkey(b"node-b")

    payload = b"hello-smanet"
    pkt = Packet(
        version=1,
        msg_type=HELLO,
        flags=0,
        src_id=src,
        dst_id=dst,
        seq=1,
        payload=payload,
    )

    raw = pkt.serialize()

    # Remove TCP length prefix
    body = raw[4:]
    parsed = Packet.parse(body)

    assert parsed.version == pkt.version
    assert parsed.msg_type == pkt.msg_type
    assert parsed.src_id == pkt.src_id
    assert parsed.dst_id == pkt.dst_id
    assert parsed.seq == pkt.seq
    assert parsed.payload == pkt.payload

    print("Packet roundtrip OK")

if __name__ == "__main__":
    test_packet_roundtrip()

