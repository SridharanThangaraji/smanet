"""
Client-side file transfer: build REQUEST, parse RESPONSE and DATA, reassemble file.
"""
import os
from smanet.file_transfer.wire import (
    TRANSFER_ID_SIZE,
    FLAG_LAST_CHUNK,
    serialize_request_get_file,
    serialize_request_list_dir,
    parse_response,
    parse_data_chunk,
)


def build_get_file_request(path: str, offset: int | None = None, max_size: int | None = None) -> tuple[bytes, bytes]:
    """Return (transfer_id, request_payload) for GET_FILE. Caller sends as REQUEST."""
    transfer_id = os.urandom(TRANSFER_ID_SIZE)
    payload = serialize_request_get_file(transfer_id, path, offset=offset, max_size=max_size)
    return transfer_id, payload


def build_list_dir_request(path: str) -> tuple[bytes, bytes]:
    """Return (transfer_id, request_payload) for LIST_DIR. Caller sends as REQUEST."""
    transfer_id = os.urandom(TRANSFER_ID_SIZE)
    payload = serialize_request_list_dir(transfer_id, path)
    return transfer_id, payload


class TransferState:
    """Holds reassembled chunks for one GET_FILE transfer."""

    def __init__(self, transfer_id: bytes, expected_size: int | None = None):
        self.transfer_id = transfer_id
        self.expected_size = expected_size
        self.chunks: dict[int, bytes] = {}
        self.done = False

    def add_chunk(self, chunk_index: int, payload: bytes, flags: int) -> None:
        self.chunks[chunk_index] = payload
        if flags & FLAG_LAST_CHUNK:
            self.done = True

    def get_data(self) -> bytes:
        if not self.chunks:
            return b""
        indices = sorted(self.chunks.keys())
        return b"".join(self.chunks[i] for i in indices)


def parse_response_payload(payload: bytes):
    """Parse RESPONSE payload; return ParsedResponse. Raises WireError on invalid payload."""
    return parse_response(payload)


def parse_data_payload(payload: bytes):
    """Parse DATA payload; return ParsedDataChunk. Raises WireError on invalid payload."""
    return parse_data_chunk(payload)


def reassemble_file(transfer_state: TransferState) -> bytes:
    """Return reassembled file bytes from completed transfer state."""
    return transfer_state.get_data()
