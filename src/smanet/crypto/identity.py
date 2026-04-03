import hashlib
from smanet.crypto.crypto import generate_ed25519_keypair


def node_id_from_pubkey(pubkey_bytes: bytes) -> bytes:
    return hashlib.sha256(pubkey_bytes).digest()


def generate_identity() -> tuple[bytes, bytes, bytes]:
    """
    Generate Ed25519 identity. Returns (private_key_32, public_key_32, node_id_32).
    """
    priv, pub = generate_ed25519_keypair()
    nid = node_id_from_pubkey(pub)
    return priv, pub, nid
