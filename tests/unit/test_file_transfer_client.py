"""Unit tests for file transfer client: build REQUEST, parse RESPONSE/DATA, reassemble."""
from smanet.file_transfer.client import (
    build_get_file_request,
    build_list_dir_request,
    parse_response_payload,
    TransferState,
    reassemble_file,
)
from smanet.file_transfer.wire import (
    serialize_response_ok_get_file,
    FLAG_LAST_CHUNK,
    TRANSFER_ID_SIZE,
    STATUS_OK,
)


def test_build_get_file_request():
    tid, payload = build_get_file_request("/public/foo.txt")
    assert len(tid) == TRANSFER_ID_SIZE
    assert payload[0] == 0x01  # GET_FILE
    assert tid == payload[1 : 1 + TRANSFER_ID_SIZE]


def test_build_list_dir_request():
    tid, payload = build_list_dir_request("/public")
    assert len(tid) == TRANSFER_ID_SIZE
    assert payload[0] == 0x02  # LIST_DIR


def test_parse_response_and_reassemble():
    tid = b"x" * TRANSFER_ID_SIZE
    resp = serialize_response_ok_get_file(tid, file_size=7, chunk_size=64)
    r = parse_response_payload(resp)
    assert r.status == STATUS_OK
    assert r.file_size == 7
    assert r.chunk_size == 64

    state = TransferState(tid, expected_size=7)
    state.add_chunk(0, b"hello ", 0)
    state.add_chunk(1, b"!", FLAG_LAST_CHUNK)
    data = reassemble_file(state)
    assert data == b"hello !"


if __name__ == "__main__":
    test_build_get_file_request()
    test_build_list_dir_request()
    test_parse_response_and_reassemble()
    print("File transfer client tests OK")
