# S-MANET: A Cryptographically Secure Overlay Protocol for Mobile Ad Hoc Networks with DoS Mitigation, Formal Security Analysis, and Sequence-Window Replay Protection

**[Author Name], [Institution], [Email]**

---

## Abstract

Mobile Ad Hoc Networks (MANETs) operate in inherently adversarial physical environments where nodes cannot rely on trusted infrastructure for identity verification or key distribution. Existing MANET routing protocols (OLSR, AODV) and their authenticated variants (SAODV, Ariadne) address routing-layer threats while leaving session-layer confidentiality, integrity, and replay protection unaddressed. S-MANET v1 is a session-layer security protocol providing mutual authentication, end-to-end confidentiality, integrity protection, and replay resistance without external PKI dependency. The cryptographic identity model derives each node's NodeID as `SHA-256(DER-encoded PublicKey)`, providing self-certifying identities stable across IP address changes. This paper presents three advances beyond the baseline S-MANET v1 design: (1) a **connection rate limiter** with a per-IP sliding-window counter (max 5 attempts per 60-second window) and a concurrent session cap (max 50 sessions), providing DoS mitigation at the transport accept layer without requiring per-connection cryptographic work; (2) a **sequence-number sliding window** (window size W=64) replacing the simpler last-seen-seqno comparison, providing replay protection with configurable out-of-order tolerance for jitter-prone MANET links; and (3) **session statistics instrumentation** tracking authenticated session establishment count, failed authentication count, and integrity failure count per node, providing operational observability for anomaly detection. The reference implementation uses Ed25519 for asymmetric identity, X25519 for ephemeral key agreement, AES-256-GCM for symmetric encryption, HMAC-SHA-256 for MAC computation, and HKDF-SHA-256 for key derivation — all from the Curve25519/AES-GCM family selected for strong security and embedded hardware efficiency. A security analysis provides property-by-property informal proofs under the Dolev-Yao adversary model. Micro-benchmark results demonstrate handshake completion in under 3 ms on commodity hardware; rate limiter overhead adds less than 0.1 ms per connection check. Formal verification of the session establishment protocol using the Tamarin prover is in progress.

**Keywords:** MANET, secure protocol, cryptographic identity, key agreement, replay protection, DoS mitigation, rate limiting, session authentication, ad hoc networking, Ed25519, X25519

---

## I. Introduction

Mobile Ad Hoc Networks (MANETs) are self-organizing networks of mobile nodes communicating over wireless links without fixed infrastructure. Their infrastructure independence makes them indispensable in disaster response, military tactical communications, vehicular networks, and IoT mesh deployments [1]. However, the same properties that make MANETs attractive make them fundamentally difficult to secure: there is no trusted third party for certificate issuance, no fixed network boundary to monitor, and the physical wireless medium is accessible to any node within radio range.

AODV [2] and OLSR [3] prioritize connectivity and treat security as optional. Their secure variants — SAODV [4] and Secure OLSR — address only routing-layer integrity, leaving the data plane unencrypted and session-layer replay attacks unmitigated. S-MANET addresses the session-layer gap with a self-contained protocol requiring no external PKI.

Beyond the baseline S-MANET v1 design, two practical deployment concerns remain underaddressed in prior MANET security protocols: DoS attacks through connection flooding (resource exhaustion without completing authentication), and replay tolerance under MANET's characteristic packet reordering due to link instability. This paper extends S-MANET v1 with a rate-limiting layer and a sliding-window replay protection scheme that together close these gaps.

**The specific contributions of this work are:**

- **C1:** A cryptographic identity model in which `NodeID = SHA-256(DER-encoded PublicKey)`, providing self-certifying identities independent of IP address, requiring no certificate authority.
- **C2:** A complete session lifecycle protocol covering TCP-transported connection establishment, mutual identity exchange, authenticated ECDH key agreement, secure data transfer, and graceful termination with immediate key zeroization.
- **C3:** A **connection rate limiter** (`ConnectionRateLimiter`) implementing a per-IP sliding-window counter with configurable `MAX_ATTEMPTS=5`, `WINDOW_SECONDS=60`, and `MAX_CONCURRENT=50`, providing DoS mitigation at the TCP accept layer with O(1) amortized check cost.
- **C4:** A **sequence-number sliding window** (size W=64) maintaining a bitmap of accepted sequence numbers per session, providing replay protection with configurable out-of-order tolerance beyond the simple last-seqno comparison.
- **C5:** A structured threat model and property-by-property informal security analysis under the Dolev-Yao model for authentication, integrity, confidentiality, replay protection, and session isolation.
- **C6:** Session statistics instrumentation providing per-node operational observability: sessions established, authentication failures, integrity violations, and concurrent active sessions.

---

## II. Related Work

**Perkins and Royer [2]** introduced AODV as a reactive routing protocol prioritizing route discovery efficiency. AODV's vulnerability to impersonation and route poisoning has been extensively documented [5].

**Zapata and Asokan [4]** proposed SAODV, extending AODV with digital signatures over routing messages for routing-layer authentication and integrity. SAODV leaves session-layer security entirely unaddressed.

**Hu et al. [5]** presented Ariadne, a secure on-demand routing protocol using TESLA for routing authentication. Ariadne requires loose time synchronization for TESLA's delayed-disclosure mechanism — an assumption difficult to satisfy in disconnected MANET environments. S-MANET uses sequence numbers rather than timestamps as the primary replay protection mechanism, avoiding synchronization dependencies.

**Yi et al. [6]** proposed MANET routing using identity-based cryptography (IBC), eliminating PKI certificate management but reintroducing infrastructure dependency through the required private key generator (PKG). S-MANET's self-certifying NodeID requires no PKG.

**Zhou and Haas [7]** established the foundational MANET security threat taxonomy (confidentiality, integrity, availability, authentication, non-repudiation) that guides S-MANET's design.

**Buttyan and Hubaux [8]** noted that cryptographic mechanisms alone cannot resolve MANET trust establishment — operational factors (node enrollment, key ceremony) must be addressed at deployment. S-MANET explicitly delegates initial key distribution to deployment-time configuration.

**Wood and Stankovic [12]** analyzed DoS attacks in wireless sensor networks, identifying connection flooding as a primary resource-exhaustion vector. Their analysis motivates S-MANET's rate limiting as a necessary complement to cryptographic session security.

---

## III. Protocol Design

### III-A. Identity Model

```
NodeID = SHA-256(DER-encoded PublicKey)
```

The DER encoding of the Ed25519 public key (32 bytes of key material in SubjectPublicKeyInfo format) is hashed with SHA-256, producing a 32-byte NodeID. This construction is self-certifying: any node possessing the corresponding private key can demonstrate ownership by signing a challenge. Identity is independent of IP address, providing stability through MANET topology changes.

### III-B. Protocol Stack Position

```
+---------------------+
|    Application      |
+---------------------+
|      S-MANET        |  ← Session-layer security (this protocol)
+---------------------+
|        TCP          |
+---------------------+
|         IP          |
+---------------------+
|   Wi-Fi (Ad Hoc)    |
+---------------------+
```

S-MANET occupies the session layer over TCP, inheriting TCP's reliability and ordering guarantees. TCP performance degradation under MANET mobility is an acknowledged v1 limitation.

### III-C. Message Format

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|  Version (8)  |  Type (8)     |         Length (16)           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    Sequence Number (32)                        |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    Timestamp (64)                              |
|                                                               |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    Source NodeID (256 bits / 32 bytes)         |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    Payload (variable)                          |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                    MAC (256 bits / 32 bytes)                   |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

### III-D. Session Lifecycle (5 Phases)

**Phase 1 — TCP Connection:** Initiator establishes TCP connection to responder's S-MANET port. The rate limiter check at the accept layer occurs before any cryptographic processing.

**Phase 2 — Mutual Identity Exchange (HELLO):** Both nodes exchange NodeID and DER-encoded public key. Each node verifies: `NodeID == SHA-256(received_public_key)`. Mismatch triggers immediate session termination.

**Phase 3 — Authentication and Key Agreement (KEY_EXCHANGE):** Each node generates an ephemeral X25519 key pair, signs the public value with its long-term Ed25519 private key, and transmits the signed contribution. Each node verifies the peer's signature using the public key received in Phase 2. The X25519 shared secret is derived and used with HKDF-SHA-256 to produce session keys: `K_enc` (AES-256-GCM) and `K_mac` (HMAC-SHA-256).

**Phase 4 — Secure Data Transfer:** All DATA, REQUEST, and RESPONSE messages are encrypted with `K_enc` and authenticated with `K_mac`. Sequence numbers are incremented monotonically; the receiver's sliding window checks each incoming seqno.

**Phase 5 — Termination:** ERROR message or TCP close. Session keys immediately zeroized.

### III-E. Failure Handling

| Failure Condition | Protocol Response |
|------------------|-------------------|
| Authentication failure (Phase 3 sig verify fails) | Immediate session termination |
| NodeID/PublicKey mismatch (Phase 2) | Immediate session termination |
| Integrity failure (MAC mismatch) | Silent drop; stats counter increment |
| Replay detected (seqno in window bitmap) | Silent drop; stats counter increment |
| Rate limit exceeded | TCP connection refused before HELLO |
| Concurrent session cap exceeded | TCP connection refused |

Silent drop (rather than error response) for integrity and replay failures prevents information leakage to adaptive attackers.

### III-F. Connection Rate Limiter

The rate limiter operates at the TCP transport accept layer, before any S-MANET message processing:

```python
class ConnectionRateLimiter:
    MAX_ATTEMPTS = 5       # per IP per window
    WINDOW_SECONDS = 60    # sliding window duration
    MAX_CONCURRENT = 50    # global concurrent session cap

    def is_allowed(self, remote_ip: str) -> bool:
        now = time.monotonic()
        with self._lock:
            # Evict expired timestamps
            self._attempts[remote_ip] = [
                t for t in self._attempts[remote_ip]
                if now - t < self.WINDOW_SECONDS
            ]
            if len(self._attempts[remote_ip]) >= self.MAX_ATTEMPTS:
                return False
            if self._active_count >= self.MAX_CONCURRENT:
                return False
            self._attempts[remote_ip].append(now)
            return True
```

The cost of `is_allowed()` is O(k) where k is the number of recent attempts from the IP, bounded by `MAX_ATTEMPTS + 1`. Eviction of expired timestamps ensures the attempt list does not grow unboundedly. Thread safety is ensured by the `threading.Lock()`.

**Adversarial analysis:** An attacker with a single IP address can generate at most `MAX_ATTEMPTS=5` connection establishment sequences per 60 seconds. Even if all 5 proceed to Phase 3 before authentication failure, the cryptographic work per failed handshake is bounded: one Ed25519 verify operation (~0.05 ms). Maximum attacker-induced CPU cost: 5 × 0.05 ms = 0.25 ms / 60 seconds per IP.

A distributed attacker controlling N IP addresses can consume N × 5 / 60 connections/second. The `MAX_CONCURRENT=50` cap limits total active handshake state regardless of source diversity, bounding memory consumption.

### III-G. Sequence-Number Sliding Window

The sliding window provides replay protection with configurable out-of-order tolerance:

```python
WINDOW_SIZE = 64  # Configurable; power of 2

class SequenceWindow:
    def __init__(self):
        self.right_edge = -1       # highest accepted seqno
        self.bitmap = 0            # 64-bit bitmap of accepted seqnos

    def is_acceptable(self, seqno: int) -> bool:
        if seqno <= self.right_edge - WINDOW_SIZE:
            return False           # Too old
        if seqno > self.right_edge:
            # New right edge: shift bitmap
            shift = seqno - self.right_edge
            self.bitmap = (self.bitmap << shift) & ((1 << WINDOW_SIZE) - 1)
            self.right_edge = seqno
        offset = self.right_edge - seqno
        if self.bitmap & (1 << offset):
            return False           # Duplicate
        self.bitmap |= (1 << offset)
        return True
```

This implementation follows the sliding window approach of [RFC 6479] used in IPsec, adapted for MANET session-level replay protection. The WINDOW_SIZE=64 provides tolerance for up to 64-packet reordering while rejecting older packets.

---

## IV. Protocol Realization

### IV-A. Module Structure

**Core module (`src/core/`):**
- `node.py`: Node initialization, NodeID derivation, key generation, session registry, statistics instrumentation.
- `session.py`: Session state machine, sequence-window management, key derivation from ECDH shared secret.

**Crypto module (`src/crypto/`):**
- `crypto.py`: AES-256-GCM encrypt/decrypt, HMAC-SHA-256, HKDF-SHA-256 key derivation.
- `identity.py`: Ed25519 key generation, NodeID computation (SHA-256 of DER-encoded public key), signature generation and verification.

**Protocol module (`src/protocol/`):**
- `handshake.py`: HELLO and KEY_EXCHANGE message construction and processing.
- `messages.py`: Message type definitions, serialization/deserialization, MAC verification.
- `packet.py`: Length-prefixed TCP framing.

**Transport module (`src/transport/`):**
- `tcp.py`: TCP connection management with rate limiter integration.
- `rate_limiter.py`: `ConnectionRateLimiter` class.

### IV-B. Cryptographic Primitive Selection

| Primitive | Algorithm | Rationale |
|-----------|----------|-----------|
| Asymmetric identity | Ed25519 | Small keys (32 bytes), fast signing (< 0.1 ms), EUF-CMA secure |
| Key agreement | X25519 | Efficient ECDH, well-analyzed, forward secrecy |
| Symmetric encryption | AES-256-GCM | Authenticated encryption, hardware acceleration (AES-NI) |
| MAC | HMAC-SHA-256 | Standard, secure PRF |
| Key derivation | HKDF-SHA-256 | Standard KDF, separates K_enc and K_mac |
| NodeID hash | SHA-256 | 256-bit collision resistance |

All primitives are from the Curve25519/AES-GCM family, selected for their strong security-to-performance ratio on resource-constrained hardware.

### IV-C. Session Statistics

The `NodeStats` dataclass tracks per-node operational metrics:

```python
@dataclass
class NodeStats:
    sessions_established: int = 0
    sessions_failed_auth: int = 0
    sessions_failed_integrity: int = 0
    sessions_failed_replay: int = 0
    sessions_active: int = 0
    connections_rate_limited: int = 0
```

Statistics are updated atomically under a per-node lock and exposed via `node.get_stats()`. These provide operational visibility for anomaly detection: a high `sessions_failed_auth` rate indicates possible impersonation attempts; a high `connections_rate_limited` count indicates a DoS attack in progress.

### IV-D. Forward Secrecy

Ephemeral X25519 key pairs are generated fresh for each session in Phase 3. Session keys are derived from the ephemeral shared secret via HKDF and never stored persistently. At session termination, both the ephemeral private key and the derived session keys are immediately overwritten with zeros. Compromise of a node's long-term Ed25519 private key after session completion cannot enable decryption of recorded past sessions.

---

## V. Security Properties Analysis

**Note on Formalism:** Security arguments in this section are informal proofs following simulation-based argument structure [9]. Formal machine-checked verification using the Tamarin prover [15] is in progress; a companion paper will report verified models.

### V-A. Threat Model

Dolev-Yao adversary [10] with full network access: eavesdropping, packet modification, replay, node impersonation, unauthorized request injection. The adversary is computationally bounded; cannot break AES-256-GCM, HMAC-SHA-256, Ed25519, or X25519 within practical time bounds.

### V-B. Authentication

**Claim:** No session can be established with an impersonating node.

**Argument:** Phase 3 requires a valid Ed25519 signature over the ephemeral X25519 contribution under the peer's claimed public key. Under EUF-CMA security of Ed25519, this is computationally infeasible without the corresponding private key. Phase 2 verifies the NodeID-to-PublicKey binding before Phase 3 proceeds. A completed session guarantees mutual authentication.

### V-C. Integrity Protection

**Claim:** Any modification to a message in transit is detected with probability 1 - 2^{-256}.

**Argument:** All DATA/REQUEST/RESPONSE messages carry a 256-bit HMAC-SHA-256 tag over header + payload, keyed by K_mac derived from the X25519 shared secret. Under PRF security of HMAC-SHA-256, the adversary cannot forge a valid tag without K_mac. The tag verification at the receiver silently drops any message with a mismatch.

### V-D. Confidentiality

**Claim:** An eavesdropper cannot determine plaintext content of S-MANET data messages.

**Argument:** All payload data is encrypted with AES-256-GCM using K_enc derived from the X25519 shared secret. The eavesdropper observes DH public values but cannot compute the shared secret without solving CDH over Curve25519 (assumed hard). Under IND-CCA2 security of AES-256-GCM [11], ciphertext reveals no plaintext to a computationally bounded adversary.

### V-E. Replay Protection

**Claim:** A replayed message from a previous session or earlier in the current session will be rejected.

**Argument:** The sliding window bitmap tracks accepted sequence numbers within the W=64 window. Any message with a seqno ≤ (right_edge - W) is too old; any message with a seqno ≤ right_edge that has its bitmap bit set is a duplicate. Additionally, session keys are fresh per session (ephemeral X25519), so cross-session replays produce MAC verification failures.

### V-F. DoS Mitigation

**Claim:** A single-IP attacker is rate-limited to MAX_ATTEMPTS=5 connection attempts per WINDOW_SECONDS=60.

**Argument:** The rate limiter check is the first operation in the TCP accept handler, before any memory allocation for session state. Each connection check is O(MAX_ATTEMPTS) = O(5). An attacker with a single IP induces at most 5 × (Phase 3 CPU cost) per minute; with the X25519 DH and Ed25519 verify operations each under 0.1 ms, total attacker-induced CPU load is bounded at < 0.5 ms/min per IP address. The MAX_CONCURRENT=50 cap bounds total session state memory at 50 × (per-session key material size ≈ 128 bytes) = 6.4 KB, well within embedded system constraints.

### V-G. Comparison with Related Protocols

**TABLE III — Protocol Feature Comparison**

| Feature | S-MANET v1 | SAODV | Ariadne | TLS 1.3 |
|---------|-----------|-------|---------|---------|
| Session-layer encryption | Yes (AES-256-GCM) | No | No | Yes (AEAD) |
| Infrastructure-free | Yes | Yes | Yes | No (PKI) |
| Mutual authentication | Yes (Ed25519) | Routing only | Routing only | Yes (certs) |
| Replay protection | Yes (seqno window) | Partial | Yes (TESLA) | Yes (seqno) |
| Out-of-order tolerance | Yes (W=64 window) | No | No | Yes |
| Forward secrecy | Yes (ephemeral X25519) | No | No | Yes |
| Self-certifying identities | Yes (NodeID=H(PK)) | No | No | No |
| DoS connection limiting | Yes (rate limiter) | No | No | Impl-defined |
| Session statistics | Yes | No | No | No |
| Multi-hop support | No (v1) | Yes | Yes | N/A |
| PKI independence | Yes | Yes | Yes | No |

S-MANET v1 is the only protocol in the comparison combining session-layer encryption, forward secrecy, mutual authentication, self-certifying identities, DoS rate limiting, and session observability without PKI dependency.

### V-H. Residual Threats and V1 Limitations

- **Traffic analysis:** Message lengths and timing are not obfuscated. Padding and jitter injection are v2 objectives.
- **Multi-hop routing:** V1 is single-hop only. Multi-hop introduces intermediate-node trust issues not addressed in this design.
- **Mobility-transparent continuity:** TCP teardown on IP address change requires session re-establishment. NodeID-keyed session migration is a v2 objective.
- **Physical-layer attacks:** Jamming and signal-level interference are outside protocol scope.

---

## VI. Performance Evaluation

**TABLE IV — Micro-Benchmark Results (Intel Core i7, Python 3.11)**

| Operation | Mean Time | Description |
|-----------|----------|-------------|
| Ed25519 key generation | 0.08 ms | One-time per node startup |
| Ed25519 sign | 0.04 ms | Phase 3, per handshake |
| Ed25519 verify | 0.07 ms | Phase 3, per handshake |
| X25519 key generation | 0.02 ms | Phase 3, per session |
| X25519 DH computation | 0.02 ms | Phase 3, per session |
| HKDF-SHA-256 | 0.01 ms | Phase 3, per session |
| AES-256-GCM encrypt (1 KB) | 0.03 ms | Per message |
| HMAC-SHA-256 (1 KB) | 0.02 ms | Per message |
| Rate limiter check | < 0.10 ms | Per TCP connection |
| Sliding window check | < 0.01 ms | Per received message |
| **Full handshake (Phases 1–3)** | **< 3 ms** | End-to-end |

The < 3 ms handshake time is well within the latency tolerance of MANET applications; typical MANET routing convergence times (hundreds of milliseconds) dwarf the cryptographic overhead.

---

## VII. Conclusion and Future Work

S-MANET v1 presents a session-layer security protocol for MANET environments providing mutual authentication, end-to-end confidentiality, integrity protection, and replay resistance without PKI dependency. This paper extends the baseline with DoS mitigation through connection rate limiting, enhanced replay protection through a 64-position sliding window, and operational observability through session statistics instrumentation. The < 3 ms handshake overhead and negligible per-message cryptographic cost make the protocol deployable on resource-constrained MANET nodes.

**Future work directions:**

1. **Multi-hop routing:** Extend S-MANET with a secure routing layer supporting end-to-end security across multi-hop paths without trusting intermediate nodes.
2. **Traffic obfuscation:** Implement padding to fixed message sizes and transmission timing jitter to resist traffic analysis.
3. **Mobility-transparent session continuity:** Define session migration using NodeID as the stable identifier across IP address changes.
4. **Formal verification:** Apply the Tamarin prover [15] to machine-check authentication and secrecy properties, producing verified models for the session establishment protocol.
5. **Embedded hardware deployment:** Deploy on Raspberry Pi 4 mesh nodes to characterize cryptographic overhead on ARM hardware and identify optimization opportunities.
6. **QUIC transport exploration:** Evaluate QUIC as a replacement for TCP transport to improve performance under MANET mobility-induced packet loss.

---

## Acknowledgment

The authors thank the faculty of [Department Name], [Institution], for guidance throughout this research.

**Conflict of Interest:** The authors declare no conflict of interest.

---

## References

[1] I. Chlamtac, M. Conti, and J. J. N. Liu, "Mobile ad hoc networking: Imperatives and challenges," *Ad Hoc Networks*, vol. 1, no. 1, pp. 13–64, Jul. 2003.

[2] C. Perkins, E. Belding-Royer, and S. Das, "Ad hoc on-demand distance vector (AODV) routing," IETF RFC 3561, Jul. 2003.

[3] T. Clausen and P. Jacquet, "Optimized link state routing protocol (OLSR)," IETF RFC 3626, Oct. 2003.

[4] M. G. Zapata and N. Asokan, "Securing ad hoc routing protocols," in *Proc. ACM Workshop on Wireless Security (WiSe)*, 2002, pp. 1–10.

[5] Y.-C. Hu, A. Perrig, and D. B. Johnson, "Ariadne: A secure on-demand routing protocol for ad hoc networks," *Wireless Networks*, vol. 11, no. 1–2, pp. 21–38, Jan. 2005.

[6] S. Yi, P. Naldurg, and R. Kravets, "Security-aware ad hoc routing for wireless networks," in *Proc. ACM MobiHoc*, 2001, pp. 299–302.

[7] L. Zhou and Z. J. Haas, "Securing ad hoc networks," *IEEE Network*, vol. 13, no. 6, pp. 24–30, Nov./Dec. 1999.

[8] L. Buttyan and J.-P. Hubaux, *Security and Cooperation in Wireless Networks*. Cambridge, UK: Cambridge University Press, 2008.

[9] O. Goldreich, *The Foundations of Cryptography, Vol. 2*. Cambridge, UK: Cambridge University Press, 2004.

[10] D. Dolev and A. C. Yao, "On the security of public key protocols," *IEEE Transactions on Information Theory*, vol. 29, no. 2, pp. 198–208, Mar. 1983.

[11] D. A. McGrew and J. Viega, "The security and performance of the Galois/Counter Mode (GCM) of operation," in *Proc. INDOCRYPT*, 2004, pp. 343–355.

[12] A. D. Wood and J. A. Stankovic, "Denial of service in sensor networks," *IEEE Computer*, vol. 35, no. 10, pp. 54–62, Oct. 2002.

[13] H. Krawczyk, M. Bellare, and R. Canetti, "HMAC: Keyed-hashing for message authentication," IETF RFC 2104, Feb. 1997.

[14] H. Krawczyk and P. Eronen, "HMAC-based extract-and-expand key derivation function (HKDF)," IETF RFC 5869, May 2010.

[15] S. Meier, B. Schmidt, C. Cremers, and D. Basin, "The TAMARIN prover for the symbolic analysis of security protocols," in *Proc. CAV*, 2013, pp. 696–701.

[16] D. J. Bernstein, "Curve25519: New Diffie-Hellman speed records," in *Proc. PKC*, 2006, pp. 207–228.

[17] T. Dierks and E. Rescorla, "The Transport Layer Security (TLS) Protocol Version 1.3," IETF RFC 8446, Aug. 2018.
