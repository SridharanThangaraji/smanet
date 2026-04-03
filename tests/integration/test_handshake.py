from smanet.crypto.identity import generate_identity
from smanet.core.session import SessionState, Session
from smanet.protocol.handshake import (
    build_hello,
    handle_hello,
    build_key_exchange,
    handle_key_exchange,
)


def test_handshake_flow():
    priv_a, pub_a, id_a = generate_identity()
    priv_b, pub_b, id_b = generate_identity()

    sess_a = Session(id_a, id_b)
    sess_b = Session(id_b, id_a)

    # HELLO (in real use we'd verify signature; here we just test state and key exchange)
    hello = build_hello(sess_a, pub_a, priv_a)
    handle_hello(sess_b, hello)

    assert sess_b.peer_pubkey == pub_a
    assert sess_b.state == SessionState.HANDSHAKE

    # KEY EXCHANGE: both generate ephemeral keys, then each receives the other's and derives session_key
    keyx_a = build_key_exchange(sess_a)
    keyx_b = build_key_exchange(sess_b)
    handle_key_exchange(sess_a, keyx_b)
    handle_key_exchange(sess_b, keyx_a)

    assert sess_a.session_key is not None
    assert sess_b.session_key is not None
    assert sess_a.session_key == sess_b.session_key
    assert sess_a.state == SessionState.SECURE
    assert sess_b.state == SessionState.SECURE

    print("Handshake OK")


if __name__ == "__main__":
    test_handshake_flow()
