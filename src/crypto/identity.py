import hashlib

def node_id_from_pubkey(pubkey_bytes: bytes) -> bytes:
    return hashlib.sha256(pubkey_bytes).digest()
