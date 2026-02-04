import socket
from src.transport.tcp import recv_packet
from src.protocol.packet import Packet
from src.crypto.identity import node_id_from_pubkey
from src.core.session import Session, SessionState
from src.protocol.messages import HELLO

HOST = "0.0.0.0"
PORT = 9001

print("[server] starting...")

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.bind((HOST, PORT))
s.listen(1)

conn, addr = s.accept()
print("[server] connection from", addr)

raw = recv_packet(conn)
pkt = Packet.parse(raw)

print("[server] received packet")
print("  type:", pkt.msg_type)
print("  payload (pubkey):", pkt.payload)

# create session
my_pub = b"server-pubkey"
my_id = node_id_from_pubkey(my_pub)
peer_id = pkt.src_id

session = Session(local_id=my_id, peer_id=peer_id)
session.state = SessionState.TCP_CONNECTED

if pkt.msg_type == HELLO:
    print("[server] HELLO accepted")
    session.state = SessionState.HANDSHAKE
else:
    print("[server] invalid message")

print("[server] session state:", session.state)

conn.close()
s.close()

