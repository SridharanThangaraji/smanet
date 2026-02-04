class Node:
    def __init__(self, node_id, private_key):
        self.node_id = node_id
        self.private_key = private_key
        self.sessions = {}

    def connect(self, address):
        raise NotImplementedError

    def accept(self, socket):
        raise NotImplementedError
