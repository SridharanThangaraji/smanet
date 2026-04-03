"""
Optional: get local MAC address (6 bytes) for HELLO. Used behind username in single S-MANET.
"""
import uuid


def get_local_mac_bytes() -> bytes | None:
    """Return 6-byte MAC address if available, else None. Platform-dependent."""
    try:
        node = uuid.getnode()
        if node == 0 or (node >> 40) == 0xFF:  # random or invalid
            return None
        return node.to_bytes(6, "big")
    except Exception:
        return None
