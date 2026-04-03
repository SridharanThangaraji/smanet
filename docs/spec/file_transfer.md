# S-MANET File Transfer (Version 1)

## 1. Overview

This document defines the file transfer application protocol layered on S-MANET.
All file operations use the existing message types REQUEST, RESPONSE, and DATA.
Payloads are the plaintext that is encrypted and placed in the S-MANET packet
payload (and integrity-protected per packet_format.md).

Only nodes in SECURE state may exchange file transfer messages.

---

## 2. Operations

| Operation   | Value | Purpose              |
|------------|-------|----------------------|
| GET_FILE   | 0x01  | Request file content |
| LIST_DIR   | 0x02  | List directory       |

---

## 3. REQUEST Payload Format

All requests carry a 16-byte transfer_id (chosen by requester) to correlate
RESPONSE and DATA with this request.

### 3.1 GET_FILE

| Field        | Size (bytes) | Description                    |
|-------------|--------------|--------------------------------|
| request_type| 1            | 0x01 (GET_FILE)                |
| transfer_id | 16           | Opaque token                   |
| path_len    | 2            | Length of path (big-endian)    |
| path        | path_len     | UTF-8 path (relative or /)     |
| offset      | 8 (optional) | Byte offset for resume (big-endian) |
| max_size    | 4 (optional) | Max bytes to return (big-endian); 0 = all |

If offset and max_size are omitted, the entire file is requested. Implementations
may omit optional fields for "full file" requests.

### 3.2 LIST_DIR

| Field         | Size (bytes) | Description                 |
|---------------|--------------|-----------------------------|
| request_type  | 1            | 0x02 (LIST_DIR)             |
| transfer_id   | 16           | Opaque token                |
| path_len      | 2            | Length of path (big-endian) |
| path          | path_len     | UTF-8 path (directory)      |

---

## 4. RESPONSE Payload Format

### 4.1 Common Header

| Field       | Size (bytes) | Description        |
|------------|--------------|--------------------|
| transfer_id| 16           | Matches REQUEST    |
| status     | 1            | See status codes   |

### 4.2 Status Codes

| Status   | Value | Meaning                          |
|----------|-------|----------------------------------|
| OK       | 0     | Request accepted                 |
| DENIED   | 1     | Access denied (policy)          |
| NOT_FOUND| 2     | Path does not exist              |
| ERROR    | 3     | Server or I/O error              |

### 4.3 If OK for GET_FILE

After common header (transfer_id, status=0):

| Field      | Size (bytes) | Description           |
|------------|--------------|------------------------|
| file_size  | 8            | Total file size (big-endian) |
| chunk_size | 4            | Chunk size used (big-endian)  |

Optional later extension: checksum_type (1), checksum (variable). Omitted in v1.

### 4.4 If OK for LIST_DIR

After common header (transfer_id, status=0):

Listing format: sequence of entries.

| Per entry  | Size (bytes) | Description        |
|------------|--------------|--------------------|
| type       | 1            | 0x01=file, 0x02=dir |
| name_len   | 2            | Big-endian         |
| name       | name_len     | UTF-8 name         |

No length prefix for the entire listing; end when no more complete entry fits.

### 4.5 If DENIED or ERROR

After common header (transfer_id, status=1 or 3):

| Field      | Size (bytes) | Description        |
|------------|--------------|--------------------|
| error_code | 2 (optional) | Big-endian code    |
| reason_len | 2 (optional) | Length of reason   |
| reason     | variable     | UTF-8 string      |

Implementations may omit error_code and reason; receiver should treat non-OK status as failure.

---

## 5. DATA Payload Format (Chunked Transfer)

Used only for GET_FILE. Server sends one or more DATA packets per transfer.

| Field       | Size (bytes) | Description                    |
|------------|--------------|--------------------------------|
| transfer_id | 16           | Matches REQUEST/RESPONSE       |
| chunk_index| 4            | Zero-based chunk index (big-endian) |
| flags      | 1            | Bit 0 = 1 if last chunk        |
| payload    | variable     | Chunk bytes                    |

Chunks are sent in order. TCP provides ordering; receiver reassembles by transfer_id and chunk_index.

---

## 6. Chunk Size

- Recommended chunk size: 65536 bytes (64 KiB).
- Server and client must agree via RESPONSE file_size and chunk_size; client uses chunk_size to know how many DATA packets to expect (or uses last-chunk flag).

---

## 7. Flow Summary

### GET_FILE

1. Client sends REQUEST (GET_FILE, transfer_id, path [, offset, max_size]).
2. Server checks access (peer_id, path). If denied → RESPONSE (transfer_id, DENIED).
3. Server resolves path under share root. If not found → RESPONSE (transfer_id, NOT_FOUND).
4. Server sends RESPONSE (transfer_id, OK, file_size, chunk_size).
5. Server sends one or more DATA (transfer_id, chunk_index, flags, payload); last chunk has flags bit 0 set.
6. Client reassembles payloads and optionally writes to file.

### LIST_DIR

1. Client sends REQUEST (LIST_DIR, transfer_id, path).
2. Server checks access. If denied → RESPONSE (transfer_id, DENIED).
3. Server resolves path. If not a directory or not found → RESPONSE (transfer_id, NOT_FOUND).
4. Server sends RESPONSE (transfer_id, OK, listing).
5. No DATA packets.

---

## 8. Error Handling

- **DENIED**: Peer is not allowed to read/list this path. No retry with same policy.
- **NOT_FOUND**: Path invalid, or outside share root, or file/dir does not exist.
- **ERROR**: Server-side failure (e.g. I/O). Client may retry.

Path handling: server MUST normalize path, reject ".." and paths that escape the share root, and resolve to a canonical path under share_root before access check and file access.

---

## 9. Summary

File transfer uses a single protocol over REQUEST/RESPONSE/DATA with explicit
transfer_id correlation, chunked DATA for GET_FILE, and status-driven error
handling. Access control is enforced by the server before sending any file
content or listing.
