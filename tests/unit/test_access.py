"""Unit tests for access control: policy, path normalization, check, config load."""
import os
import tempfile

from smanet.access.policy import Policy, Rule
from smanet.access.check import normalize_path, check, GET_FILE, LIST_DIR
from smanet.access.config import load_policy


def test_rule_matches_peer():
    nid = b"a" * 32
    r = Rule(path_prefix="/public", allow_read=True, allow_list=True, node_id=nid)
    assert r.matches_peer(nid, None) is True
    assert r.matches_peer(b"b" * 32, None) is False
    r_u = Rule(path_prefix="/", allow_read=True, allow_list=True, username="alice")
    assert r_u.matches_peer(b"x" * 32, "alice") is True
    assert r_u.matches_peer(b"x" * 32, "bob") is False


def test_rule_matches_path():
    r = Rule(path_prefix="/public", allow_read=True, allow_list=True, node_id=b"a" * 32)
    assert r.matches_path("/public") is True
    assert r.matches_path("/public/") is True
    assert r.matches_path("/public/foo") is True
    assert r.matches_path("/public/foo/bar") is True
    assert r.matches_path("/") is False
    assert r.matches_path("/other") is False
    assert r.matches_path("/publicity") is False

    r_root = Rule(path_prefix="/", allow_read=True, allow_list=True, node_id=b"a" * 32)
    assert r_root.matches_path("/") is True
    assert r_root.matches_path("/anything") is True


def test_normalize_path_rejects_dotdot():
    with tempfile.TemporaryDirectory() as d:
        rel, abs_path = normalize_path(d, "foo/../bar")
        assert rel is None and abs_path is None
        rel, abs_path = normalize_path(d, "..")
        assert rel is None and abs_path is None


def test_normalize_path_under_root():
    with tempfile.TemporaryDirectory() as d:
        rel, abs_path = normalize_path(d, "")
        assert rel == "/"
        assert abs_path == os.path.normpath(d)
        rel, abs_path = normalize_path(d, "public")
        assert rel == "/public"
        assert os.path.normpath(abs_path) == os.path.normpath(os.path.join(d, "public"))
        rel, abs_path = normalize_path(d, "public/foo")
        assert rel == "/public/foo"


def test_normalize_path_outside_root():
    with tempfile.TemporaryDirectory() as tmp:
        rel, abs_path = normalize_path(tmp, "../other")
        assert rel is None and abs_path is None


def test_check_allow_deny():
    peer_a = b"a" * 32
    peer_b = b"b" * 32
    policy = Policy(
        share_root="/var/share",
        rules=[
            Rule(path_prefix="/public", allow_read=True, allow_list=True, node_id=peer_a),
            Rule(path_prefix="/restricted", allow_read=True, allow_list=False, node_id=peer_b),
        ],
    )
    assert check(policy, peer_a, "/public", GET_FILE) is True
    assert check(policy, peer_a, "/public/file", GET_FILE) is True
    assert check(policy, peer_a, "/public", LIST_DIR) is True
    assert check(policy, peer_b, "/public", GET_FILE) is False
    assert check(policy, peer_b, "/restricted", GET_FILE) is True
    assert check(policy, peer_b, "/restricted", LIST_DIR) is False
    assert check(policy, peer_b, "/restricted/x", GET_FILE) is True
    assert check(policy, peer_a, "/restricted", GET_FILE) is False


def test_check_by_username():
    policy = Policy(
        share_root="/var/share",
        rules=[
            Rule(path_prefix="/public", allow_read=True, allow_list=True, username="alice"),
        ],
    )
    assert check(policy, b"x" * 32, "/public", GET_FILE, "alice") is True
    assert check(policy, b"x" * 32, "/public", GET_FILE, "bob") is False


def test_check_default_deny():
    policy = Policy(share_root="/var/share", rules=[])
    assert check(policy, b"x" * 32, "/anything", GET_FILE) is False
    assert check(policy, b"x" * 32, "/", LIST_DIR) is False


def test_load_policy_json():
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
        f.write('{"share_root": "/tmp/share", "rules": [{"username": "alice", "path_prefix": "/public"}]}')
        f.flush()
        path = f.name
    try:
        policy = load_policy(path)
        assert policy.share_root == "/tmp/share" or os.path.normpath(policy.share_root) == os.path.normpath("/tmp/share")
        assert len(policy.rules) == 1
        assert policy.rules[0].path_prefix == "/public"
        assert policy.rules[0].username == "alice"
    finally:
        os.unlink(path)


if __name__ == "__main__":
    test_rule_matches_peer()
    test_rule_matches_path()
    test_normalize_path_rejects_dotdot()
    test_normalize_path_under_root()
    test_normalize_path_outside_root()
    test_check_allow_deny()
    test_check_default_deny()
    test_check_by_username()
    test_load_policy_json()
    print("Access control tests OK")
