import socket

def open_connection(addr, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((addr, port))
    return s

def send_packet(sock, data: bytes):
    length = len(data).to_bytes(4, "big")
    sock.sendall(length + data)

def recv_packet(sock):
    hdr = sock.recv(4)
    if not hdr:
        return None
    length = int.from_bytes(hdr, "big")
    return sock.recv(length)
