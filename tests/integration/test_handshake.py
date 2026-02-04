from src.crypto.identity import node_id_from_pubkey
from src.core.session import SessionState, Session
from src.protocol.handshake import (
    build_hello,
    handle_hello,
    build_key_exchange,
    handle_key_exchange,
)

def test_handshake_flow():
    pub_a = b"pubkey-A"
    pub_b = b"pubkey-B"

    id_a = node_id_from_pubkey(pub_a)
    id_b = node_id_from_pubkey(pub_b)

    sess_a = Session(id_a, id_b)
    sess_b = Session(id_b, id_a)

    # HELLO
    hello = build_hello(sess_a, pub_a)
    handle_hello(sess_b, hello)

    assert sess_b.peer_pubkey == pub_a
    assert sess_b.state == SessionState.HANDSHAKE

    # KEY EXCHANGE
    keyx = build_key_exchange(sess_b)
    handle_key_exchange(sess_a, keyx)

    assert sess_a.session_token == sess_b.session_token
    assert sess_a.state == SessionState.SECURE

    print("Handshake OK")

if __name__ == "__main__":
    test_handshake_flow()

