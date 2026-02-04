def encrypt(data: bytes, key: bytes) -> bytes:
    raise NotImplementedError

def decrypt(data: bytes, key: bytes) -> bytes:
    raise NotImplementedError

def sign(data: bytes, privkey):
    raise NotImplementedError

def verify(data: bytes, sig, pubkey) -> bool:
    raise NotImplementedError
