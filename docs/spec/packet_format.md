# S-MANET Packet Format (Version 1)

## 1. Overview

This document defines the exact packet structure used by the S-MANET protocol.
All protocol messages are encapsulated within this packet format and carried
over a reliable TCP byte stream.

Any packet not conforming to this format MUST be rejected.

---

## 2. Design Principles

- Deterministic parsing
- Explicit versioning
- Cryptographic integrity before processing
- Replay protection
- Transport-independent framing

---

## 3. Packet Framing

Because TCP is a byte stream, explicit framing is required.

Each packet is framed as:

| Length (4 bytes) | Packet Body (variable) |

- Length is an unsigned 32-bit integer (network byte order)
- Length specifies the size of Packet Body only

---

## 4. Packet Body Structure

The packet body consists of a fixed-size header followed by a variable payload.

### Packet Header (Fixed Size)

| Field | Size (bytes) | Description |
|------|-------------|-------------|
| Version | 1 | Protocol version |
| Message Type | 1 | Message identifier |
| Flags | 1 | Reserved for future use |
| Header Length | 1 | Header length in bytes |
| Source NodeID | 32 | SHA-256 hash of source public key |
| Destination NodeID | 32 | SHA-256 hash of destination public key |
| Sequence Number | 8 | Monotonic counter |
| Timestamp | 8 | Unix time (milliseconds) |
| Payload Length | 4 | Length of encrypted payload |

**Total Header Size:** 88 bytes

---

## 5. Payload Section

The payload section contains the encrypted message content.

| Encrypted Payload | Variable |

- Encryption is applied before transmission
- Payload format depends on Message Type
- Payload content is opaque to intermediate nodes

---

## 6. Integrity Section

Each packet concludes with an integrity field.

| MAC / Signature | Variable |

- Message Authentication Code (MAC) or digital signature
- Computed over:
  - Header
  - Encrypted Payload
- Excludes the Length field

Integrity verification MUST occur before payload decryption.

---

## 7. Message Type Values

| Message | Value |
|------|------|
| HELLO | 0x01 |
| KEY_EXCHANGE | 0x02 |
| REQUEST | 0x03 |
| RESPONSE | 0x04 |
| DATA | 0x05 |
| ERROR | 0x06 |

All other values are invalid.

---

## 8. Replay Protection

Replay protection is enforced using:

- Sequence Number (monotonic per session)
- Timestamp window validation

Packets with:
- Duplicate sequence numbers
- Timestamps outside acceptable bounds

MUST be dropped.

---

## 9. Validation Rules (Strict Order)

Upon receiving a packet:

1. Read framing length
2. Parse header fields
3. Verify protocol version
4. Verify destination NodeID
5. Verify integrity (MAC/signature)
6. Validate sequence number
7. Validate timestamp
8. Decrypt payload
9. Dispatch by message type

Failure at any stage results in packet discard.

---

## 10. Extensibility

- Flags field reserved for future protocol extensions
- Version field enables backward-incompatible upgrades
- Header Length allows optional fields in future versions

---

## 11. Security Considerations

- Header fields are integrity-protected
- Payload confidentiality depends on encryption scheme
- No plaintext application data is transmitted
- Packet modification is detectable with cryptographic certainty

---

## 12. Summary

This packet format provides a deterministic, secure, and extensible
foundation for S-MANET protocol operation over TCP.

All implementations MUST conform strictly to this specification.
