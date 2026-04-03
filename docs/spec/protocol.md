# S-MANET Protocol Specification (Version 1)

## 1. Overview

S-MANET is a secure overlay protocol designed for mobile ad hoc networks (MANETs).
The protocol provides authenticated, integrity-protected, and optionally encrypted
communication between peer nodes without relying on infrastructure or IP-based identity.

All application traffic between nodes is carried exclusively through the S-MANET protocol.

This document specifies version 1 of the protocol, focused on:
- Two-node communication
- End-to-end security
- Transport over TCP or UDP (same packet format)
- File request and data transfer

---

## 2. Design Goals

The protocol is designed to satisfy the following goals:

- Decentralized operation (no central authority)
- Identity-based addressing independent of IP addresses
- End-to-end integrity protection for all traffic
- Authentication of all communicating nodes
- Resistance to packet modification and replay attacks
- Simplicity and correctness over raw performance

---

## 3. Threat Model

The protocol assumes the following adversary capabilities:

- Eavesdropping on wireless traffic
- Packet modification in transit
- Packet replay
- Node impersonation attempts
- Unauthorized file or service requests

The protocol does not attempt to hide traffic volume or timing patterns in version 1.

---

## 4. Node Identity Model (Single S-MANET)

Each device has a **unique username** (human-readable name) and a cryptographic identity:

- **Username**: Unique per device; shown to other devices when they connect. Access control can be by username.
- **Public/private key pair** generated locally; **NodeID** = hash(public key), globally unique.
- **IP and MAC** are used behind the username (transport delivery, optional MAC in HELLO). They are not used as the primary identifier; the username (and NodeID) identify the peer.

HELLO carries: username + public key (+ optional 6-byte MAC). The server learns the peer’s name and address (IP from the socket, optional MAC from HELLO) and can display “alice (192.168.1.1) connected” and enforce rules by username.

---

## 5. Protocol Architecture

The protocol is implemented as an overlay above TCP or UDP:

Application
↓
S-MANET Protocol
↓
TCP or UDP Transport
↓
IP
↓
Wi-Fi (ad-hoc or mesh mode)

- **TCP**: Reliable byte stream; one packet = length-prefixed frame. No security from the transport.
- **UDP**: One S-MANET packet per datagram (same length-prefixed format). Packet size should respect path MTU (e.g. ≤1472 bytes payload) to avoid fragmentation. No reliability or ordering guarantees from the transport; the protocol assumes one request/response per exchange or application-level handling of loss.

---

## 6. Traffic Categories

The protocol supports four categories of traffic:

1. Control messages
   - Neighbor handshake
   - Session establishment
   - Key exchange

2. Request messages
   - File or resource requests

3. Response messages
   - Request acceptance or rejection
   - Metadata exchange

4. Data messages
   - Encrypted payload transfer

All traffic must be encapsulated within a valid S-MANET packet.

---

## 7. Message Types

Version 1 defines the following message types:

- HELLO
- KEY_EXCHANGE
- REQUEST
- RESPONSE
- DATA
- ERROR

No other message types are permitted.

---

## 8. Packet Processing Rules

- All packets must be authenticated
- All payloads must be integrity-protected
- Packets failing validation are silently dropped
- Replay protection is enforced using sequence numbers and timestamps
- Unauthorized requests are rejected with a signed ERROR message

---

## 9. Encryption and Integrity

Version 1 uses end-to-end encryption:

- Payloads are encrypted at the source node
- Payloads are decrypted only by the destination node
- Forwarding nodes (future versions) cannot modify encrypted content

Integrity is ensured via cryptographic message authentication.

---

## 10. Session Lifecycle

A session between two nodes follows these stages:

1. TCP connection establishment
2. Mutual identity exchange
3. Authentication and key agreement
4. Secure session active
5. Encrypted traffic exchange
6. Session termination

No application data may be exchanged before stage 4.

---

## 11. Failure Handling

- Authentication failure: session termination
- Integrity failure: packet drop
- Replay detection: packet drop
- Unsupported message type: ERROR response

---

## 12. Versioning

Protocol versioning is mandatory.
Nodes receiving packets with unsupported versions must reject them.

---

## 13. Limitations (Version 1)

Version 1 does not support:
- Multi-hop routing
- Mobility-aware optimization
- Traffic obfuscation
- Denial-of-service mitigation

These features are deferred to future versions.

---

## 14. Summary

S-MANET version 1 establishes a secure foundation for decentralized communication
in ad hoc networks by separating identity from transport addressing and enforcing
strict security guarantees on all traffic.

This specification serves as the authoritative reference for the protocol behavior.
