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

    def next_seq(self):
        self.seq += 1
        return self.seq

