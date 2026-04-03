"""
Strong crypto for S-MANET: Ed25519 signing, X25519 key agreement, HKDF, ChaCha20-Poly1305 AEAD.
"""
import struct
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.exceptions import InvalidTag
import os

# Ed25519: 32-byte private seed, 32-byte public key, 64-byte signature
# X25519: 32-byte private, 32-byte public
# ChaCha20-Poly1305: 32-byte key, 12-byte nonce, 16-byte tag

HKDF_SALT = b"smanet-v1-salt"
HKDF_INFO = b"smanet-v1-session"
NONCE_SIZE = 12
TAG_SIZE = 16


class CryptoError(Exception):
    pass


# --- Ed25519 identity and signing ---


def generate_ed25519_keypair() -> tuple[bytes, bytes]:
    """Return (private_key_32_bytes, public_key_32_bytes)."""
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()
    priv_bytes = priv.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_bytes = pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return priv_bytes, pub_bytes


def sign(data: bytes, privkey: bytes) -> bytes:
    """Sign data with Ed25519; return 64-byte signature."""
    key = Ed25519PrivateKey.from_private_bytes(privkey)
    return key.sign(data)


def verify(data: bytes, signature: bytes, pubkey: bytes) -> bool:
    """Verify Ed25519 signature; return True if valid."""
    if len(signature) != 64 or len(pubkey) != 32:
        return False
    try:
        key = Ed25519PublicKey.from_public_bytes(pubkey)
        key.verify(signature, data)
        return True
    except Exception:
        return False


# --- X25519 key agreement ---


def generate_x25519_keypair() -> tuple[bytes, bytes]:
    """Return (private_key_32_bytes, public_key_32_bytes)."""
    priv = X25519PrivateKey.generate()
    pub = priv.public_key()
    priv_bytes = priv.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_bytes = pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return priv_bytes, pub_bytes


def x25519_shared_secret(our_priv: bytes, their_pub: bytes) -> bytes:
    """Compute 32-byte shared secret from X25519 ECDH."""
    priv = X25519PrivateKey.from_private_bytes(our_priv)
    pub = X25519PublicKey.from_public_bytes(their_pub)
    return priv.exchange(pub)


def hkdf_derive_key(shared_secret: bytes, length: int = 32) -> bytes:
    """Derive session key from shared secret using HKDF-SHA256."""
    h = HKDF(
        algorithm=hashes.SHA256(),
        length=length,
        salt=HKDF_SALT,
        info=HKDF_INFO,
    )
    return h.derive(shared_secret)


# --- ChaCha20-Poly1305 AEAD ---


def encrypt_aead(plaintext: bytes, key: bytes, nonce: bytes, aad: bytes = b"") -> tuple[bytes, bytes]:
    """
    Encrypt with ChaCha20-Poly1305. Returns (ciphertext, tag).
    aad is authenticated but not encrypted (e.g. packet header).
    """
    if len(key) != 32 or len(nonce) != NONCE_SIZE:
        raise CryptoError("invalid key or nonce length")
    chacha = ChaCha20Poly1305(key)
    combined = chacha.encrypt(nonce, plaintext, aad)
    # combined is ciphertext || tag (tag is last 16 bytes)
    return combined[:-TAG_SIZE], combined[-TAG_SIZE:]


def decrypt_aead(ciphertext: bytes, tag: bytes, key: bytes, nonce: bytes, aad: bytes = b"") -> bytes:
    """Decrypt and verify tag. Raises CryptoError on invalid tag."""
    if len(key) != 32 or len(nonce) != NONCE_SIZE or len(tag) != TAG_SIZE:
        raise CryptoError("invalid key, nonce, or tag length")
    chacha = ChaCha20Poly1305(key)
    try:
        return chacha.decrypt(nonce, ciphertext + tag, aad)
    except InvalidTag:
        raise CryptoError("invalid tag")


# --- Legacy API (used by callers that expect encrypt/decrypt with single key) ---


def encrypt(data: bytes, key: bytes) -> bytes:
    """Legacy: not used for session encryption (use encrypt_aead with nonce and aad)."""
    nonce = os.urandom(NONCE_SIZE)
    ct, tag = encrypt_aead(data, key, nonce)
    return nonce + ct + tag


def decrypt(data: bytes, key: bytes) -> bytes:
    """Legacy: decrypt data produced by encrypt() above."""
    if len(data) < NONCE_SIZE + TAG_SIZE:
        raise CryptoError("ciphertext too short")
    nonce = data[:NONCE_SIZE]
    tag = data[-TAG_SIZE:]
    ct = data[NONCE_SIZE:-TAG_SIZE]
    return decrypt_aead(ct, tag, key, nonce)


def nonce_from_seq(seq: int) -> bytes:
    """Derive 12-byte nonce from packet sequence number (deterministic, unique per seq)."""
    return struct.pack("!Q", seq) + b"\x00\x00\x00\x00"
