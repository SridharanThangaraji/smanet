class SessionState:
    INIT = "INIT"
    TCP_CONNECTED = "TCP_CONNECTED"
    HANDSHAKE = "HANDSHAKE"
    SECURE = "SECURE"
    TERMINATING = "TERMINATING"
    CLOSED = "CLOSED"


class Session:
    def __init__(self, local_id: bytes, peer_id: bytes):
        self.local_id = local_id
        self.peer_id = peer_id
        self.state = SessionState.INIT
        self.seq = 0
        self.peer_pubkey = None
        self.session_token = None
        self.local_username: str = ""
        self.peer_username: str | None = None
        self.peer_addr: tuple | None = None
        self.peer_mac: bytes | None = None
        self.eph_priv: bytes | None = None
        self.eph_pub: bytes | None = None
        self.peer_eph_pub: bytes | None = None
        self.session_key: bytes | None = None
        self.last_recv_seq: int = 0

    def next_seq(self):
        self.seq += 1
        return self.seq
