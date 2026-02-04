# S-MANET State Machine (Version 1)

## 1. Overview

This document defines the state machine governing the behavior of S-MANET nodes.
All nodes MUST follow this state machine to ensure correctness and security.

The protocol operates over a single TCP connection per peer.

---

## 2. Node States

Each node maintains a per-peer session state.

### Defined States

- INIT
- TCP_CONNECTED
- HANDSHAKE
- SECURE
- TERMINATING
- CLOSED

---

## 3. State Descriptions

### INIT
- Initial state
- No active connection
- Only TCP connection establishment allowed

---

### TCP_CONNECTED
- TCP connection established
- No protocol messages exchanged yet
- Only HELLO messages permitted

Invalid packets: all except HELLO

---

### HANDSHAKE
- Identity exchange in progress
- Key exchange in progress
- Authentication required

Permitted messages:
- HELLO
- KEY_EXCHANGE
- ERROR

Application data is NOT allowed.

---

### SECURE
- Secure session established
- Session keys active
- Replay protection enabled

Permitted messages:
- REQUEST
- RESPONSE
- DATA
- ERROR

All packets MUST be encrypted and authenticated.

---

### TERMINATING
- Session shutdown in progress
- No new application traffic allowed
- ERROR messages allowed

---

### CLOSED
- Connection closed
- All session state destroyed

---

## 4. State Transitions

| Current State | Event | Next State |
|-------------|------|-----------|
| INIT | TCP connect | TCP_CONNECTED |
| TCP_CONNECTED | HELLO received | HANDSHAKE |
| HANDSHAKE | Auth success | SECURE |
| HANDSHAKE | Auth failure | TERMINATING |
| SECURE | Session error | TERMINATING |
| TERMINATING | TCP close | CLOSED |

---

## 5. Message Handling Rules

### HELLO
- Valid only in TCP_CONNECTED and HANDSHAKE
- Contains NodeID and public key
- Must be signed

---

### KEY_EXCHANGE
- Valid only in HANDSHAKE
- Establishes session keys
- Must be authenticated

---

### REQUEST
- Valid only in SECURE
- Requests a resource or file

---

### RESPONSE
- Valid only in SECURE
- Accepts or rejects a request

---

### DATA
- Valid only in SECURE
- Encrypted payload transfer

---

### ERROR
- Valid in any state except CLOSED
- Must be authenticated

---

## 6. Error Handling

- Invalid message in any state → immediate session termination
- Integrity failure → silent drop
- Replay detection → silent drop
- Authentication failure → TERMINATING state

---

## 7. Security Invariants

At all times:
- No application data before SECURE
- No unauthenticated messages processed
- No state rollback allowed
- No packet accepted out-of-order

---

## 8. Summary

This state machine enforces strict ordering, security guarantees,
and prevents unauthorized data exchange prior to session establishment.

All implementations MUST strictly adhere to this behavior.
