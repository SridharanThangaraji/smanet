"""
Path normalization and access check.
"""
import os
from smanet.access.policy import Policy

# Operation identifiers for check()
GET_FILE = "get_file"
LIST_DIR = "list_dir"


def normalize_path(share_root: str, request_path: str) -> tuple[str | None, str | None]:
    """
    Resolve request_path to a canonical path under share_root.
    Rejects '..' and paths that escape share_root.
    Returns (canonical_relative_path, absolute_fs_path) or (None, None) if invalid.
    canonical_relative_path uses leading slash, e.g. "/" or "/public/foo", for policy matching.
    absolute_fs_path is the real path for file I/O.
    """
    root = os.path.normpath(os.path.abspath(share_root.rstrip("/") or "/"))
    path = request_path.replace("\\", "/").strip("/") or ""
    if ".." in path.split("/"):
        return None, None
    if path == "":
        full = root
    else:
        full = os.path.normpath(os.path.join(root, path))
    if not full.startswith(root) or (len(full) > len(root) and full[len(root)] != os.sep):
        return None, None
    # Relative part for policy (with leading slash)
    rel = full[len(root):].replace(os.sep, "/") or "/"
    if not rel.startswith("/"):
        rel = "/" + rel
    return rel, full


def check(
    policy: Policy,
    peer_id: bytes,
    canonical_path: str,
    operation: str,
    peer_username: str | None = None,
) -> bool:
    """
    Return True if peer (by peer_id and/or peer_username) is allowed to perform operation on canonical_path.
    operation is GET_FILE or LIST_DIR. Access control by unique username (single S-MANET).
    """
    if operation == GET_FILE:
        need_read = True
        need_list = False
    elif operation == LIST_DIR:
        need_read = False
        need_list = True
    else:
        return False

    for rule in policy.rules:
        if not rule.matches_peer(peer_id, peer_username):
            continue
        if not rule.matches_path(canonical_path):
            continue
        if need_read and rule.allow_read:
            return True
        if need_list and rule.allow_list:
            return True
    return False
