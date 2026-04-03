"""
Split file content into fixed-size chunks for DATA packets.
"""
CHUNK_SIZE = 65536  # 64 KiB per docs/spec/file_transfer.md


def iter_chunks(data: bytes, chunk_size: int = CHUNK_SIZE):
    """Yield (chunk_index, chunk_bytes, is_last)."""
    n = 0
    off = 0
    while off < len(data):
        chunk = data[off : off + chunk_size]
        off += len(chunk)
        is_last = off >= len(data)
        yield n, chunk, is_last
        n += 1
