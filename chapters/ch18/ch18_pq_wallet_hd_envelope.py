#!/usr/bin/env python3
"""
Chapter 18: Hardened Post-Quantum HD Seed Derivation, Watch-Only Address Pool,
and Memory-Budgeted Hardware Signing Envelope
Book 1: The Quantum Clock - Next-Generation Post-Quantum Blockchains (Mete Altinkaya)

Demonstrates:
  1) hardened 32-byte seed derivation xi_i with SHAKE256 and domain separation
     (as used by FIPS 204 Algorithm 6, ML-DSA.KeyGen_internal),
  2) a compact watch-only pool of 32-byte address hashes (no xpub),
  3) Secure Element stack-RAM budget checks from pqm4 figures,
  4) splitting a signed transaction into 255-byte short APDUs and ~400-byte
     animated-QR frames.

The public-key commitment in generate_watch_only_pool() is a deterministic model
stand-in; a production wallet runs the real KeyGen_internal(xi).
Python 3, standard library only (hashlib).

Run:
    python3 ch18_pq_wallet_hd_envelope.py
"""
"""
Hardened Post-Quantum HD Key Derivation, Watch-Only Address Pool,
and Memory-Budgeted Hardware Signing Envelope (Book 1, Chapter 18).
Uses Python standard library only (SHAKE256 / SHA3-256).
"""
from dataclasses import dataclass
import hashlib
import math
import struct
from typing import Dict, List


@dataclass(frozen=True)
class PQAlgoProfile:
    algo_id: int
    name: str
    sk_bytes: int
    pk_bytes: int
    sig_bytes: int
    pqm4_clean_sign_stack: int      # Reference Cortex-M4 stack (bytes)
    pqm4_stream_sign_stack: int     # Streaming / low-RAM stack (bytes)
    requires_fpu_f64: bool          # IEEE-754 double-precision signing risk
    stateful_monotonic: bool        # NIST SP 800-208 FIPS 140-3 L3+ requirement


# Verified profiles from FIPS 204, FIPS 205, NIST SP 800-208, and pqm4
PQ_PROFILES: Dict[str, PQAlgoProfile] = {
    "ML-DSA-65": PQAlgoProfile(
        algo_id=0x01, name="ML-DSA-65",
        sk_bytes=4032, pk_bytes=1952, sig_bytes=3309,
        pqm4_clean_sign_stack=79624, pqm4_stream_sign_stack=6556,
        requires_fpu_f64=False, stateful_monotonic=False,
    ),
    "FN-DSA-512": PQAlgoProfile(
        algo_id=0x02, name="FN-DSA-512",
        sk_bytes=1281, pk_bytes=897, sig_bytes=666,
        pqm4_clean_sign_stack=42000, pqm4_stream_sign_stack=14000,
        requires_fpu_f64=True, stateful_monotonic=False,
    ),
    "SLH-DSA-128s": PQAlgoProfile(
        algo_id=0x03, name="SLH-DSA-128s",
        sk_bytes=64, pk_bytes=32, sig_bytes=7856,
        pqm4_clean_sign_stack=4500, pqm4_stream_sign_stack=3200,
        requires_fpu_f64=False, stateful_monotonic=False,
    ),
    "XMSS-SHA2_20": PQAlgoProfile(
        algo_id=0x04, name="XMSS-SHA2_20",
        sk_bytes=64, pk_bytes=64, sig_bytes=2820,
        pqm4_clean_sign_stack=8000, pqm4_stream_sign_stack=4096,
        requires_fpu_f64=False, stateful_monotonic=True,
    ),
}


def derive_hardened_seed(
    master_seed: bytes, algo_id: int, account: int, index: int
) -> bytes:
    """
    Derives a 32-byte deterministic seed xi_i for FIPS 204 Alg. 6
    (ML-DSA.KeyGen_internal(xi)) or FIPS 205 KeyGen_internal.
    Strictly hardened: no xpub/CKDpub derivation is possible.
    """
    if len(master_seed) != 32:
        raise ValueError("Master seed must be exactly 32 bytes (256 bits).")
    domain = b"PQ-HD-WALLET-V1"
    path_bytes = struct.pack(">BII", algo_id, account, index)
    return hashlib.shake_256(domain + master_seed + path_bytes).digest(32)


def generate_watch_only_pool(
    master_seed: bytes, profile: PQAlgoProfile, account: int, count: int
) -> List[bytes]:
    """
    Pre-generates count 32-byte address hashes inside the hardware signer
    so a watch-only app can issue fresh addresses without an xpub.
    1,000 addresses = only 32 KB exported instead of ~1.95 MB of ML-DSA pubkeys.
    """
    pool: List[bytes] = []
    for idx in range(count):
        xi = derive_hardened_seed(master_seed, profile.algo_id, account, idx)
        # In production: pk = KeyGen_internal(xi).pk; modeled deterministically here
        mock_pk_commitment = hashlib.shake_256(
            b"PK-COMMIT" + bytes([profile.algo_id]) + xi
        ).digest(64)
        addr_hash = hashlib.sha3_256(
            bytes([profile.algo_id]) + mock_pk_commitment
        ).digest()
        pool.append(addr_hash)
    return pool


def evaluate_hardware_envelope(
    profile: PQAlgoProfile,
    tx_body_bytes: int,
    se_ram_budget_bytes: int = 32768,
    is_fips_140_3_l3_hsm: bool = False,
) -> Dict[str, object]:
    """
    Checks silicon feasibility (RAM, FPU side-channel, SP 800-208 counter)
    and computes Short-APDU (255 B) and Animated-QR (~400 B/frame) chunk counts.
    """
    envelope_bytes = 16 + tx_body_bytes + profile.pk_bytes + profile.sig_bytes
    short_apdu_chunks = math.ceil(envelope_bytes / 255)
    qr_ur_frames = math.ceil(envelope_bytes / 400)

    warnings: List[str] = []
    if profile.pqm4_stream_sign_stack > se_ram_budget_bytes:
        warnings.append("EXCEEDS_SE_RAM_EVEN_STREAMING")
    elif profile.pqm4_clean_sign_stack > se_ram_budget_bytes:
        warnings.append("REQUIRES_STREAMING_MATRIX_EXPANSION")
    if profile.requires_fpu_f64 and not is_fips_140_3_l3_hsm:
        warnings.append("HIGH_FPU_SIDE_CHANNEL_RISK_ON_SE")
    if profile.stateful_monotonic and not is_fips_140_3_l3_hsm:
        warnings.append("BLOCKED_ON_CONSUMER_SE_SP800_208_REQUIRES_HSM_L3")

    return {
        "algo": profile.name,
        "envelope_bytes": envelope_bytes,
        "short_apdu_chunks_255B": short_apdu_chunks,
        "animated_qr_frames_400B": qr_ur_frames,
        "fits_32KB_se_streaming": profile.pqm4_stream_sign_stack <= se_ram_budget_bytes,
        "warnings": warnings,
    }


if __name__ == "__main__":
    seed = hashlib.sha3_256(b"demo-master-seed-never-use-in-prod").digest()
    pool = generate_watch_only_pool(seed, PQ_PROFILES["ML-DSA-65"], account=0, count=1000)
    print(f"Watch-only pool: {len(pool)} hashes = {len(pool) * 32:,} bytes (32 KB)")
    for prof in PQ_PROFILES.values():
        print(evaluate_hardware_envelope(prof, tx_body_bytes=250))
