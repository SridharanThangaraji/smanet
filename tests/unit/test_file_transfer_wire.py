"""Unit tests for file transfer wire format (REQUEST, RESPONSE, DATA)."""
import os
from smanet.file_transfer.wire import (
    GET_FILE,
    LIST_DIR,
    STATUS_OK,
    STATUS_DENIED,
    STATUS_NOT_FOUND,
    STATUS_ERROR,
    ENTRY_FILE,
    ENTRY_DIR,
    FLAG_LAST_CHUNK,
    TRANSFER_ID_SIZE,
    serialize_request_get_file,
    serialize_request_list_dir,
    parse_request,
    serialize_response_ok_get_file,
    serialize_response_ok_list_dir,
    serialize_response_denied,
    serialize_response_not_found,
    serialize_response_error,
    parse_response,
    serialize_data_chunk,
    parse_data_chunk,
    WireError,
)


def test_request_get_file_roundtrip():
    tid = os.urandom(TRANSFER_ID_SIZE)
    raw = serialize_request_get_file(tid, "/public/foo.txt")
    p = parse_request(raw)
    assert p.request_type == GET_FILE
    assert p.transfer_id == tid
    assert p.path == "/public/foo.txt"
    assert p.offset is None
    assert p.max_size is None

    raw2 = serialize_request_get_file(tid, "bar", offset=100, max_size=4096)
    p2 = parse_request(raw2)
    assert p2.request_type == GET_FILE
    assert p2.path == "bar"
    assert p2.offset == 100
    assert p2.max_size == 4096


def test_request_list_dir_roundtrip():
    tid = os.urandom(TRANSFER_ID_SIZE)
    raw = serialize_request_list_dir(tid, "/public")
    p = parse_request(raw)
    assert p.request_type == LIST_DIR
    assert p.transfer_id == tid
    assert p.path == "/public"


def test_response_ok_get_file_roundtrip():
    tid = os.urandom(TRANSFER_ID_SIZE)
    raw = serialize_response_ok_get_file(tid, file_size=1000, chunk_size=65536)
    r = parse_response(raw)
    assert r.transfer_id == tid
    assert r.status == STATUS_OK
    assert r.file_size == 1000
    assert r.chunk_size == 65536
    assert r.entries is None


def test_response_ok_list_dir_roundtrip():
    tid = os.urandom(TRANSFER_ID_SIZE)
    entries = [(ENTRY_FILE, "a.txt"), (ENTRY_DIR, "subdir")]
    raw = serialize_response_ok_list_dir(tid, entries)
    r = parse_response(raw)
    assert r.transfer_id == tid
    assert r.status == STATUS_OK
    assert r.file_size is None
    assert r.chunk_size is None
    assert r.entries == entries


def test_response_denied_roundtrip():
    tid = os.urandom(TRANSFER_ID_SIZE)
    raw = serialize_response_denied(tid, error_code=1, reason="forbidden")
    r = parse_response(raw)
    assert r.transfer_id == tid
    assert r.status == STATUS_DENIED
    assert r.error_code == 1
    assert r.reason == "forbidden"


def test_response_not_found():
    tid = os.urandom(TRANSFER_ID_SIZE)
    raw = serialize_response_not_found(tid)
    r = parse_response(raw)
    assert r.status == STATUS_NOT_FOUND


def test_response_error():
    tid = os.urandom(TRANSFER_ID_SIZE)
    raw = serialize_response_error(tid, reason="I/O error")
    r = parse_response(raw)
    assert r.status == STATUS_ERROR
    assert r.reason == "I/O error"


def test_data_chunk_roundtrip():
    tid = os.urandom(TRANSFER_ID_SIZE)
    payload = b"chunk data here"
    raw = serialize_data_chunk(tid, chunk_index=0, flags=FLAG_LAST_CHUNK, payload=payload)
    d = parse_data_chunk(raw)
    assert d.transfer_id == tid
    assert d.chunk_index == 0
    assert d.flags == FLAG_LAST_CHUNK
    assert d.payload == payload

    raw2 = serialize_data_chunk(tid, chunk_index=1, flags=0, payload=b"second")
    d2 = parse_data_chunk(raw2)
    assert d2.chunk_index == 1
    assert d2.flags == 0
    assert d2.payload == b"second"


def test_wire_error_transfer_id():
    try:
        serialize_request_get_file(b"short", "/x")
    except WireError as e:
        assert "16 bytes" in str(e)


if __name__ == "__main__":
    test_request_get_file_roundtrip()
    test_request_list_dir_roundtrip()
    test_response_ok_get_file_roundtrip()
    test_response_ok_list_dir_roundtrip()
    test_response_denied_roundtrip()
    test_response_not_found()
    test_response_error()
    test_data_chunk_roundtrip()
    test_wire_error_transfer_id()
    print("File transfer wire tests OK")
