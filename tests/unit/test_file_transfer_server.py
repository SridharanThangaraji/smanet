"""Unit tests for file transfer server handler (with mock policy and send_cb)."""
import tempfile
from pathlib import Path

from smanet.access.policy import Policy, Rule
from smanet.file_transfer.server import handle_request
from smanet.file_transfer.wire import (
    serialize_request_get_file,
    serialize_request_list_dir,
    parse_response,
    parse_data_chunk,
    FLAG_LAST_CHUNK,
    TRANSFER_ID_SIZE,
    STATUS_OK,
    STATUS_DENIED,
    STATUS_NOT_FOUND,
)


def test_handle_get_file_allowed():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "foo.txt").write_text("hello world")
        policy = Policy(
            share_root=d,
            rules=[Rule(path_prefix="/", allow_read=True, allow_list=True, node_id=b"a" * 32)],
        )
        sent = []

        def send_cb(session, msg_type, payload):
            sent.append((msg_type, payload))

        class MockSession:
            peer_id = b"a" * 32
            peer_username = None

        tid = b"t" * TRANSFER_ID_SIZE
        req = serialize_request_get_file(tid, "foo.txt")
        handle_request(MockSession(), req, policy, send_cb)

        assert len(sent) >= 2  # RESPONSE + at least one DATA
        resp_type, resp_payload = sent[0]
        assert resp_type == 0x04
        r = parse_response(resp_payload)
        assert r.status == STATUS_OK
        assert r.file_size == 11
        assert r.chunk_size == 65536

        chunks = []
        for msg_type, payload in sent[1:]:
            assert msg_type == 0x05
            d = parse_data_chunk(payload)
            chunks.append((d.chunk_index, d.flags, d.payload))
        chunks.sort(key=lambda x: x[0])
        assert len(chunks) == 1
        assert chunks[0][1] == FLAG_LAST_CHUNK
        assert chunks[0][2] == b"hello world"


def test_handle_get_file_denied():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "secret.txt").write_text("secret")
        policy = Policy(
            share_root=d,
            rules=[Rule(path_prefix="/public", allow_read=True, allow_list=True, node_id=b"a" * 32)],
        )
        sent = []

        def send_cb(session, msg_type, payload):
            sent.append((msg_type, payload))

        class MockSession:
            peer_id = b"b" * 32
            peer_username = None

        tid = b"t" * TRANSFER_ID_SIZE
        req = serialize_request_get_file(tid, "secret.txt")
        handle_request(MockSession(), req, policy, send_cb)

        assert len(sent) == 1
        r = parse_response(sent[0][1])
        assert r.status == STATUS_DENIED


def test_handle_list_dir_allowed():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "a.txt").touch()
        (Path(d) / "subdir").mkdir()
        policy = Policy(
            share_root=d,
            rules=[Rule(path_prefix="/", allow_read=True, allow_list=True, node_id=b"a" * 32)],
        )
        sent = []

        def send_cb(session, msg_type, payload):
            sent.append((msg_type, payload))

        class MockSession:
            peer_id = b"a" * 32
            peer_username = None

        tid = b"t" * TRANSFER_ID_SIZE
        req = serialize_request_list_dir(tid, "")
        handle_request(MockSession(), req, policy, send_cb)

        assert len(sent) == 1
        r = parse_response(sent[0][1])
        assert r.status == STATUS_OK
        assert r.entries is not None
        names = [e[1] for e in r.entries]
        assert "a.txt" in names
        assert "subdir" in names


def test_handle_not_found():
    with tempfile.TemporaryDirectory() as d:
        policy = Policy(
            share_root=d,
            rules=[Rule(path_prefix="/", allow_read=True, allow_list=True, node_id=b"a" * 32)],
        )
        sent = []

        def send_cb(session, msg_type, payload):
            sent.append((msg_type, payload))

        class MockSession:
            peer_id = b"a" * 32
            peer_username = None

        tid = b"t" * TRANSFER_ID_SIZE
        req = serialize_request_get_file(tid, "nonexistent.txt")
        handle_request(MockSession(), req, policy, send_cb)

        assert len(sent) == 1
        r = parse_response(sent[0][1])
        assert r.status == STATUS_NOT_FOUND


if __name__ == "__main__":
    test_handle_get_file_allowed()
    test_handle_get_file_denied()
    test_handle_list_dir_allowed()
    test_handle_not_found()
    print("File transfer server tests OK")
