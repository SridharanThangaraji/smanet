"""
Server-side file transfer: handle REQUEST, check access, send RESPONSE + DATA.
"""
import os
from smanet.access.policy import Policy
from smanet.access.check import normalize_path, check, GET_FILE as AC_GET_FILE, LIST_DIR as AC_LIST_DIR
from smanet.file_transfer.wire import (
    parse_request,
    GET_FILE,
    ENTRY_FILE,
    ENTRY_DIR,
    FLAG_LAST_CHUNK,
    serialize_response_ok_get_file,
    serialize_response_ok_list_dir,
    serialize_response_denied,
    serialize_response_not_found,
    serialize_response_error,
    serialize_data_chunk,
    WireError,
)
from smanet.file_transfer.chunking import iter_chunks, CHUNK_SIZE


def handle_request(
    session,
    request_payload: bytes,
    policy: Policy,
    send_cb,
) -> None:
    """
    Parse REQUEST payload, check access, and send RESPONSE (and DATA for GET_FILE).
    send_cb(session, msg_type: int, payload: bytes) is called for each packet to send.
    """
    try:
        req = parse_request(request_payload)
    except WireError:
        return  # Silently drop malformed request

    transfer_id = req.transfer_id
    rel_path, abs_path = normalize_path(policy.share_root, req.path or "/")
    if rel_path is None:
        payload = serialize_response_not_found(transfer_id)
        send_cb(session, 0x04, payload)  # RESPONSE
        return

    if req.request_type == GET_FILE:
        op = AC_GET_FILE
    else:
        op = AC_LIST_DIR

    if not check(policy, session.peer_id, rel_path, op, session.peer_username):
        payload = serialize_response_denied(transfer_id, reason="access denied")
        send_cb(session, 0x04, payload)
        return

    if req.request_type == GET_FILE:
        _handle_get_file(session, req, abs_path, send_cb)
    else:
        _handle_list_dir(session, req, abs_path, send_cb)


def _handle_get_file(session, req, abs_path: str, send_cb):
    transfer_id = req.transfer_id
    if not os.path.isfile(abs_path):
        payload = serialize_response_not_found(transfer_id)
        send_cb(session, 0x04, payload)
        return
    try:
        with open(abs_path, "rb") as f:
            data = f.read()
    except OSError:
        payload = serialize_response_error(transfer_id, reason="I/O error")
        send_cb(session, 0x04, payload)
        return

    offset = req.offset or 0
    max_size = req.max_size
    if max_size is not None and max_size > 0:
        data = data[offset : offset + max_size]
    else:
        data = data[offset:]
    file_size = len(data)

    resp = serialize_response_ok_get_file(transfer_id, file_size=file_size, chunk_size=CHUNK_SIZE)
    send_cb(session, 0x04, resp)  # RESPONSE

    for chunk_index, chunk, is_last in iter_chunks(data):
        flags = FLAG_LAST_CHUNK if is_last else 0
        payload = serialize_data_chunk(transfer_id, chunk_index, flags, chunk)
        send_cb(session, 0x05, payload)  # DATA


def _handle_list_dir(session, req, abs_path: str, send_cb):
    transfer_id = req.transfer_id
    if not os.path.isdir(abs_path):
        payload = serialize_response_not_found(transfer_id)
        send_cb(session, 0x04, payload)
        return
    try:
        names = sorted(os.listdir(abs_path))
    except OSError:
        payload = serialize_response_error(transfer_id, reason="I/O error")
        send_cb(session, 0x04, payload)
        return

    entries = []
    for name in names:
        full = os.path.join(abs_path, name)
        typ = ENTRY_DIR if os.path.isdir(full) else ENTRY_FILE
        entries.append((typ, name))

    payload = serialize_response_ok_list_dir(transfer_id, entries)
    send_cb(session, 0x04, payload)
