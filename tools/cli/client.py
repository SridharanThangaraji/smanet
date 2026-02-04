import socket
from src.transport.tcp import send_packet
from src.protocol.handshake import build_hello
from src.crypto.identity import node_id_from_pubkey
from src.core.session import Session

SERVER_IP = "10.113.238.254"   # <-- CHANGE to server laptop IP
PORT = 9001

my_pub = b"client-pubkey"
peer_pub = b"server-pubkey"

my_id = node_id_from_pubkey(my_pub)
peer_id = node_id_from_pubkey(peer_pub)

session = Session(local_id=my_id, peer_id=peer_id)

sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect((SERVER_IP, PORT))

pkt = build_hello(session, my_pub)
send_packet(sock, pkt.serialize()[4:])  # remove length prefix duplication

print("[client] HELLO sent")

sock.close()

