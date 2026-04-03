"""Unit tests for crypto: Ed25519, X25519, HKDF, ChaCha20-Poly1305."""
from smanet.crypto.crypto import (
    generate_ed25519_keypair,
    sign,
    verify,
    generate_x25519_keypair,
    x25519_shared_secret,
    hkdf_derive_key,
    encrypt_aead,
    decrypt_aead,
    nonce_from_seq,
    CryptoError,
)


def test_ed25519_sign_verify():
    priv, pub = generate_ed25519_keypair()
    data = b"hello world"
    sig = sign(data, priv)
    assert len(sig) == 64
    assert verify(data, sig, pub) is True
    assert verify(data + b"x", sig, pub) is False
    assert verify(data, sig + b"\x00", pub) is False


def test_x25519_shared_secret():
    priv_a, pub_a = generate_x25519_keypair()
    priv_b, pub_b = generate_x25519_keypair()
    shared_a = x25519_shared_secret(priv_a, pub_b)
    shared_b = x25519_shared_secret(priv_b, pub_a)
    assert shared_a == shared_b
    assert len(shared_a) == 32


def test_hkdf_derive_key():
    shared = b"x" * 32
    key = hkdf_derive_key(shared)
    assert len(key) == 32
    assert key != shared


def test_aead_roundtrip():
    key = b"k" * 32
    nonce = b"n" * 12
    plain = b"secret message"
    aad = b"header"
    ct, tag = encrypt_aead(plain, key, nonce, aad=aad)
    assert len(tag) == 16
    dec = decrypt_aead(ct, tag, key, nonce, aad=aad)
    assert dec == plain


def test_aead_wrong_tag_fails():
    key = b"k" * 32
    nonce = b"n" * 12
    ct, tag = encrypt_aead(b"x", key, nonce)
    try:
        decrypt_aead(ct, b"\x00" * 16, key, nonce)
    except CryptoError:
        pass
    else:
        raise AssertionError("expected CryptoError")


def test_nonce_from_seq():
    n = nonce_from_seq(1)
    assert len(n) == 12
    assert n == b"\x00\x00\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00"


if __name__ == "__main__":
    test_ed25519_sign_verify()
    test_x25519_shared_secret()
    test_hkdf_derive_key()
    test_aead_roundtrip()
    test_aead_wrong_tag_fails()
    test_nonce_from_seq()
    print("Crypto tests OK")
