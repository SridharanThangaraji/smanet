"""
Wire format for file transfer: REQUEST, RESPONSE, DATA payloads.
All multi-byte integers are big-endian.
"""
import struct
from dataclasses import dataclass

# Request types
GET_FILE = 0x01
LIST_DIR = 0x02

# Status codes
STATUS_OK = 0
STATUS_DENIED = 1
STATUS_NOT_FOUND = 2
STATUS_ERROR = 3

# Listing entry types
ENTRY_FILE = 0x01
ENTRY_DIR = 0x02

# Data chunk flags
FLAG_LAST_CHUNK = 0x01

TRANSFER_ID_SIZE = 16


class WireError(Exception):
    pass


# --- REQUEST ---


def serialize_request_get_file(
    transfer_id: bytes,
    path: str,
    offset: int | None = None,
    max_size: int | None = None,
) -> bytes:
    if len(transfer_id) != TRANSFER_ID_SIZE:
        raise WireError("transfer_id must be 16 bytes")
    path_bytes = path.encode("utf-8")
    if len(path_bytes) > 0xFFFF:
        raise WireError("path too long")
    buf = struct.pack("!B", GET_FILE) + transfer_id + struct.pack("!H", len(path_bytes)) + path_bytes
    if offset is not None:
        buf += struct.pack("!Q", offset)
    if max_size is not None:
        buf += struct.pack("!I", max_size)
    return buf


def serialize_request_list_dir(transfer_id: bytes, path: str) -> bytes:
    if len(transfer_id) != TRANSFER_ID_SIZE:
        raise WireError("transfer_id must be 16 bytes")
    path_bytes = path.encode("utf-8")
    if len(path_bytes) > 0xFFFF:
        raise WireError("path too long")
    return struct.pack("!B", LIST_DIR) + transfer_id + struct.pack("!H", len(path_bytes)) + path_bytes


@dataclass
class ParsedRequest:
    request_type: int
    transfer_id: bytes
    path: str
    offset: int | None
    max_size: int | None


def parse_request(payload: bytes) -> ParsedRequest:
    if len(payload) < 1 + TRANSFER_ID_SIZE + 2:
        raise WireError("REQUEST payload too short")
    request_type = payload[0]
    if request_type not in (GET_FILE, LIST_DIR):
        raise WireError(f"invalid request_type {request_type}")
    transfer_id = payload[1 : 1 + TRANSFER_ID_SIZE]
    path_len = struct.unpack_from("!H", payload, 1 + TRANSFER_ID_SIZE)[0]
    off = 1 + TRANSFER_ID_SIZE + 2
    if len(payload) < off + path_len:
        raise WireError("REQUEST truncated at path")
    path = payload[off : off + path_len].decode("utf-8")
    off += path_len
    offset, max_size = None, None
    if request_type == GET_FILE and len(payload) >= off + 8:
        offset = struct.unpack_from("!Q", payload, off)[0]
        off += 8
        if len(payload) >= off + 4:
            max_size = struct.unpack_from("!I", payload, off)[0]
    return ParsedRequest(request_type=request_type, transfer_id=transfer_id, path=path, offset=offset, max_size=max_size)


# --- RESPONSE ---


def serialize_response_common(transfer_id: bytes, status: int) -> bytes:
    if len(transfer_id) != TRANSFER_ID_SIZE:
        raise WireError("transfer_id must be 16 bytes")
    return transfer_id + struct.pack("!B", status)


def serialize_response_ok_get_file(transfer_id: bytes, file_size: int, chunk_size: int) -> bytes:
    return serialize_response_common(transfer_id, STATUS_OK) + struct.pack("!QI", file_size, chunk_size)


def serialize_response_ok_list_dir(transfer_id: bytes, entries: list[tuple[int, str]]) -> bytes:
    buf = serialize_response_common(transfer_id, STATUS_OK)
    for typ, name in entries:
        name_bytes = name.encode("utf-8")
        if len(name_bytes) > 0xFFFF:
            raise WireError("entry name too long")
        buf += struct.pack("!BH", typ, len(name_bytes)) + name_bytes
    return buf


def serialize_response_denied(transfer_id: bytes, error_code: int | None = None, reason: str | None = None) -> bytes:
    buf = serialize_response_common(transfer_id, STATUS_DENIED)
    buf += struct.pack("!H", error_code if error_code is not None else 0)
    if reason:
        r = reason.encode("utf-8")
        buf += struct.pack("!H", len(r)) + r
    return buf


def serialize_response_not_found(transfer_id: bytes) -> bytes:
    return serialize_response_common(transfer_id, STATUS_NOT_FOUND)


def serialize_response_error(transfer_id: bytes, error_code: int | None = None, reason: str | None = None) -> bytes:
    buf = serialize_response_common(transfer_id, STATUS_ERROR)
    buf += struct.pack("!H", error_code if error_code is not None else 0)
    if reason:
        r = reason.encode("utf-8")
        buf += struct.pack("!H", len(r)) + r
    return buf


@dataclass
class ParsedResponse:
    transfer_id: bytes
    status: int
    file_size: int | None = None
    chunk_size: int | None = None
    entries: list[tuple[int, str]] | None = None
    error_code: int | None = None
    reason: str | None = None


def parse_response(payload: bytes) -> ParsedResponse:
    if len(payload) < TRANSFER_ID_SIZE + 1:
        raise WireError("RESPONSE payload too short")
    transfer_id = payload[:TRANSFER_ID_SIZE]
    status = payload[TRANSFER_ID_SIZE]
    off = TRANSFER_ID_SIZE + 1
    file_size, chunk_size = None, None
    entries = None
    error_code, reason = None, None

    if status == STATUS_OK:
        if len(payload) - off == 12:
            # GET_FILE response: exactly file_size(8) + chunk_size(4)
            file_size, chunk_size = struct.unpack_from("!QI", payload, off)
            off += 12
        else:
            # LIST_DIR response: sequence of (type, name_len, name)
            entries = []
            while off + 3 <= len(payload):
                typ = payload[off]
                name_len = struct.unpack_from("!H", payload, off + 1)[0]
                off += 3
                if off + name_len > len(payload):
                    break
                name = payload[off : off + name_len].decode("utf-8")
                off += name_len
                entries.append((typ, name))
    elif status in (STATUS_DENIED, STATUS_ERROR):
        # error_code (2) then optional reason_len (2) + reason
        if len(payload) >= off + 2:
            error_code = struct.unpack_from("!H", payload, off)[0]
            off += 2
            if len(payload) >= off + 2:
                reason_len = struct.unpack_from("!H", payload, off)[0]
                off += 2
                if reason_len > 0 and off + reason_len <= len(payload):
                    reason = payload[off : off + reason_len].decode("utf-8")

    return ParsedResponse(
        transfer_id=transfer_id,
        status=status,
        file_size=file_size,
        chunk_size=chunk_size,
        entries=entries,
        error_code=error_code,
        reason=reason,
    )


# --- DATA ---


def serialize_data_chunk(transfer_id: bytes, chunk_index: int, flags: int, payload: bytes) -> bytes:
    if len(transfer_id) != TRANSFER_ID_SIZE:
        raise WireError("transfer_id must be 16 bytes")
    return transfer_id + struct.pack("!IB", chunk_index, flags) + payload


@dataclass
class ParsedDataChunk:
    transfer_id: bytes
    chunk_index: int
    flags: int
    payload: bytes


def parse_data_chunk(payload: bytes) -> ParsedDataChunk:
    if len(payload) < TRANSFER_ID_SIZE + 4 + 1:
        raise WireError("DATA payload too short")
    transfer_id = payload[:TRANSFER_ID_SIZE]
    chunk_index, flags = struct.unpack_from("!IB", payload, TRANSFER_ID_SIZE)
    data = payload[TRANSFER_ID_SIZE + 5:]
    return ParsedDataChunk(transfer_id=transfer_id, chunk_index=chunk_index, flags=flags, payload=data)
