import struct
import time

# Constants
NODE_ID_LEN = 32

class PacketError(Exception):
    pass


class Packet:
    """
    Represents a single S-MANET packet.
    Implements serialization and parsing according to packet_format.md
    """

    HEADER_FMT = "!BBBB32s32sQQI"
    HEADER_SIZE = struct.calcsize(HEADER_FMT)

    def __init__(
        self,
        version: int,
        msg_type: int,
        flags: int,
        src_id: bytes,
        dst_id: bytes,
        seq: int,
        payload: bytes,
        mac: bytes = b"",
        timestamp: int | None = None,
    ):
        if len(src_id) != NODE_ID_LEN or len(dst_id) != NODE_ID_LEN:
            raise PacketError("Invalid NodeID length")

        self.version = version
        self.msg_type = msg_type
        self.flags = flags
        self.src_id = src_id
        self.dst_id = dst_id
        self.seq = seq
        self.timestamp = timestamp if timestamp is not None else int(time.time() * 1000)
        self.payload = payload
        self.mac = mac

    def serialize(self) -> bytes:
        payload_len = len(self.payload)

        header = struct.pack(
            self.HEADER_FMT,
            self.version,
            self.msg_type,
            self.flags,
            self.HEADER_SIZE,
            self.src_id,
            self.dst_id,
            self.seq,
            self.timestamp,
            payload_len,
        )

        body = header + self.payload + self.mac

        # TCP framing: prepend length
        return struct.pack("!I", len(body)) + body

    @classmethod
    def parse(cls, data: bytes) -> "Packet":
        if len(data) < cls.HEADER_SIZE:
            raise PacketError("Packet too short")

        header = data[:cls.HEADER_SIZE]
        rest = data[cls.HEADER_SIZE:]

        (
            version,
            msg_type,
            flags,
            header_len,
            src_id,
            dst_id,
            seq,
            timestamp,
            payload_len,
        ) = struct.unpack(cls.HEADER_FMT, header)

        if header_len != cls.HEADER_SIZE:
            raise PacketError("Invalid header length")

        if len(rest) < payload_len:
            raise PacketError("Truncated payload")

        payload = rest[:payload_len]
        mac = rest[payload_len:]

        pkt = cls(
            version=version,
            msg_type=msg_type,
            flags=flags,
            src_id=src_id,
            dst_id=dst_id,
            seq=seq,
            payload=payload,
            mac=mac,
            timestamp=timestamp,
        )

        return pkt

