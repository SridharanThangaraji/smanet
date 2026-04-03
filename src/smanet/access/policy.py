"""
Access policy model: rules by username or node_id, share root.
Single S-MANET: access control by unique username (IP/MAC behind the scenes).
"""
from dataclasses import dataclass


@dataclass
class Rule:
    """Access rule: match by username and/or node_id + path prefix + permissions."""
    path_prefix: str
    allow_read: bool
    allow_list: bool
    node_id: bytes | None = None
    username: str | None = None

    def matches_peer(self, peer_id: bytes, peer_username: str | None) -> bool:
        if self.node_id is not None and self.node_id != peer_id:
            return False
        if self.username is not None:
            uname = (peer_username or "").strip()
            if uname != self.username.strip():
                return False
        return True

    def matches_path(self, canonical_path: str) -> bool:
        prefix = self.path_prefix.rstrip("/") or "/"
        path = canonical_path.rstrip("/") or "/"
        if prefix == "/":
            return True
        if path == prefix:
            return True
        return path.startswith(prefix + "/")


@dataclass
class Policy:
    """Access policy: share root and list of rules. Default deny."""
    share_root: str
    rules: list[Rule]

    def __post_init__(self):
        self.share_root = self.share_root.rstrip("/") or "/"
